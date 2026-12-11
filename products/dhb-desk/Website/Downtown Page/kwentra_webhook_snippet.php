// DHB - Kwentra webhook receiver (availability)
// WPCode PHP snippet, location: Run Everywhere.
// POST /wp-json/dhb/v1/kwentra  <- Kwentra Settings > Integrations > Webhooks (Data Type: Availability Data, Basic Authentication)
// Settings page: Settings > DHB Kwentra (owner sets the Basic Auth username + password there; only a hash is stored).
// Payloads that look like guest/reservation data are dropped and never stored.

if ( ! defined( 'DHB_KW_OPT' ) ) {
	define( 'DHB_KW_OPT', 'dhb_kwentra' );        // array( user, pass_hash )
	define( 'DHB_KW_LOG', 'dhb_kwentra_log' );    // last 20 deliveries (meta + preview)
	define( 'DHB_KW_LAST', 'dhb_kwentra_last' );  // last accepted availability payload (raw JSON string)
}

if ( ! function_exists( 'dhb_kw_auth_header' ) ) {
	function dhb_kw_auth_header() {
		foreach ( array( 'HTTP_AUTHORIZATION', 'REDIRECT_HTTP_AUTHORIZATION' ) as $k ) {
			if ( ! empty( $_SERVER[ $k ] ) ) { return trim( wp_unslash( $_SERVER[ $k ] ) ); }
		}
		if ( function_exists( 'getallheaders' ) ) {
			foreach ( (array) getallheaders() as $k => $v ) { if ( 'authorization' === strtolower( $k ) ) { return trim( $v ); } }
		}
		if ( isset( $_SERVER['PHP_AUTH_USER'] ) ) { return 'Basic ' . base64_encode( wp_unslash( $_SERVER['PHP_AUTH_USER'] ) . ':' . wp_unslash( isset( $_SERVER['PHP_AUTH_PW'] ) ? $_SERVER['PHP_AUTH_PW'] : '' ) ); }
		return '';
	}
	function dhb_kw_log( $entry ) {
		$log = get_option( DHB_KW_LOG, array() );
		if ( ! is_array( $log ) ) { $log = array(); }
		array_unshift( $log, $entry );
		update_option( DHB_KW_LOG, array_slice( $log, 0, 20 ), false );
	}
	// Kwentra room type id -> DHB unit code (each unit is its own room type in Kwentra; read 26 Nov 2026)
	function dhb_kw_map() {
		return array( 1 => 'G-102', 2 => 'G-103', 3 => 'G-303', 4 => 'G-403', 5 => 'G-503', 6 => 'G-603', 7 => 'G-302', 8 => 'G-402', 9 => 'G-502',
			10 => 'B-207', 11 => 'B-407', 12 => 'B-607', 13 => 'G-101', 14 => 'B-301', 15 => 'B-302', 16 => 'B-401', 17 => 'B-402', 18 => 'B-601', 19 => 'B-602',
			20 => 'G-201', 21 => 'G-301', 22 => 'G-401', 23 => 'G-501', 24 => 'G-601', 25 => 'G-104', 26 => 'G-204', 27 => 'G-304', 28 => 'G-404', 29 => 'G-504', 30 => 'G-604',
			34 => 'B-603', 35 => 'B-604', 36 => 'G-602' );
	}
	// store inventory per unit/date/channel: option dhb_kwentra_inv = code => date => array( channel => avail ). to_date is inclusive.
	function dhb_kw_ingest( $rows ) {
		$map   = dhb_kw_map();
		$inv   = get_option( 'dhb_kwentra_inv', array() );
		if ( ! is_array( $inv ) ) { $inv = array(); }
		$today = wp_date( 'Y-m-d' );
		$max   = wp_date( 'Y-m-d', time() + 450 * DAY_IN_SECONDS );
		$n     = 0;
		foreach ( (array) $rows as $r ) {
			$rt = isset( $r['room_type'] ) ? (int) $r['room_type'] : 0;
			$a  = isset( $r['from_date'] ) ? (string) $r['from_date'] : '';
			$b  = isset( $r['to_date'] ) ? (string) $r['to_date'] : '';
			if ( ! isset( $map[ $rt ] ) || ! preg_match( '/^\d{4}-\d{2}-\d{2}$/', $a ) || ! preg_match( '/^\d{4}-\d{2}-\d{2}$/', $b ) ) { continue; }
			$code = $map[ $rt ];
			$ch   = isset( $r['channel'] ) ? (string) (int) $r['channel'] : '0';
			$av   = isset( $r['avail'] ) ? (int) $r['avail'] : 0;
			if ( $a < $today ) { $a = $today; }
			if ( $b > $max ) { $b = $max; }
			for ( $d = $a, $guard = 0; $d <= $b && $guard < 460; $d = gmdate( 'Y-m-d', strtotime( $d . ' +1 day' ) ), $guard++ ) {
				$inv[ $code ][ $d ][ $ch ] = $av;
				$n++;
			}
		}
		foreach ( $inv as $c => $dates ) {
			foreach ( $dates as $d => $v ) { if ( $d < $today ) { unset( $inv[ $c ][ $d ] ); } }
		}
		update_option( 'dhb_kwentra_inv', $inv, false );
		update_option( 'dhb_kwentra_inv_time', current_time( 'c' ), false );
		return $n;
	}
	function dhb_kw_looks_personal( $body ) {
		return (bool) preg_match( '/"(guest|guests|first_?name|last_?name|full_?name|email|phone|mobile|passport|nationality|national_?id|birth|address)"\s*:/i', $body );
	}
}

// WordPress core treats any "Authorization: Basic" header on a REST request as an Application Password login
// and rejects unknown usernames before our callback runs. Our webhook user is not a WP user, so skip that for this route only.
add_filter( 'application_password_is_api_request', function ( $is ) {
	$uri = isset( $_SERVER['REQUEST_URI'] ) ? (string) wp_unslash( $_SERVER['REQUEST_URI'] ) : '';
	return ( false !== strpos( $uri, '/dhb/v1/kwentra' ) || false !== strpos( $uri, 'rest_route=/dhb/v1/kwentra' ) ) ? false : $is;
}, 99 );

add_action( 'rest_api_init', function () {
	register_rest_route( 'dhb/v1', '/kwentra', array(
		'methods'             => array( 'POST', 'PUT' ),
		'permission_callback' => '__return_true', // auth is checked inside so every attempt is logged
		'callback'            => function ( WP_REST_Request $req ) {
			$cfg  = get_option( DHB_KW_OPT, array() );
			$hdr  = dhb_kw_auth_header();
			$ip   = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
			$body = (string) $req->get_body();
			$meta = array( 't' => current_time( 'mysql' ), 'ip' => $ip, 'bytes' => strlen( $body ), 'ct' => (string) $req->get_header( 'content_type' ) );
			if ( empty( $cfg['user'] ) || empty( $cfg['pass_hash'] ) ) {
				dhb_kw_log( $meta + array( 'status' => 'refused: receiver not configured yet' ) );
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'not_configured' ), 503 );
			}
			if ( 0 !== stripos( $hdr, 'Basic ' ) ) {
				dhb_kw_log( $meta + array( 'status' => 'refused: no Basic Authorization header received' ) );
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'no_auth_header' ), 401 );
			}
			$pair = explode( ':', (string) base64_decode( substr( $hdr, 6 ) ), 2 );
			if ( 2 !== count( $pair ) || ! hash_equals( (string) $cfg['user'], $pair[0] ) || ! wp_check_password( $pair[1], $cfg['pass_hash'] ) ) {
				dhb_kw_log( $meta + array( 'status' => 'refused: wrong username or password' ) );
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'bad_credentials' ), 401 );
			}
			if ( dhb_kw_looks_personal( $body ) ) {
				// keep only the field-name skeleton (no values) so we can tell reservation data from availability data
				$paths = array();
				$walk  = function ( $v, $p ) use ( &$walk, &$paths ) {
					if ( is_array( $v ) ) {
						$list = array_keys( $v ) === range( 0, count( $v ) - 1 );
						foreach ( $v as $k => $x ) { $walk( $x, $list ? $p . '[]' : ( $p ? $p . '.' : '' ) . $k ); if ( $list ) { break; } }
					} else { $paths[ $p ] = gettype( $v ); }
				};
				$j = json_decode( $body, true );
				if ( is_array( $j ) ) { $walk( $j, '' ); }
				$skel = array();
				foreach ( $paths as $p => $t ) { $skel[] = $p . ':' . $t; }
				dhb_kw_log( $meta + array( 'status' => 'dropped: looks like guest/reservation data (choose Data Type = Availability Data)', 'keys' => 'fields only: ' . implode( ', ', array_slice( $skel, 0, 120 ) ) ) );
				return new WP_REST_Response( array( 'ok' => true, 'stored' => false ), 200 );
			}
			$json = json_decode( $body, true );
			$keys = is_array( $json ) ? implode( ', ', array_slice( array_keys( $json ), 0, 15 ) ) : '(not JSON)';
			update_option( DHB_KW_LAST, $body, false );
			update_option( 'dhb_kwentra_last_time', current_time( 'mysql' ), false );
			$nights = 0;
			if ( is_array( $json ) && 'availability' === ( $json['data_type'] ?? '' ) && ! empty( $json['data']['inventory_counts'] ) ) {
				$nights = dhb_kw_ingest( $json['data']['inventory_counts'] );
			}
			dhb_kw_log( $meta + array( 'status' => 'accepted · ' . $nights . ' unit-nights stored', 'keys' => $keys, 'preview' => substr( $body, 0, 4000 ) ) );
			delete_transient( 'dhb_av_v1' );
			return new WP_REST_Response( array( 'ok' => true ), 200 );
		},
	) );
} );

/* ---------- Settings > DHB Kwentra ---------- */
add_action( 'admin_menu', function () {
	add_options_page( 'DHB Kwentra', 'DHB Kwentra', 'manage_options', 'dhb-kwentra', function () {
		if ( ! current_user_can( 'manage_options' ) ) { return; }
		$msg = '';
		if ( isset( $_POST['dhb_kw_save'] ) && check_admin_referer( 'dhb_kw_save' ) ) {
			$cfg  = get_option( DHB_KW_OPT, array() );
			$user = sanitize_user( wp_unslash( $_POST['dhb_kw_user'] ?? '' ), true );
			$pass = (string) wp_unslash( $_POST['dhb_kw_pass'] ?? '' );
			if ( '' !== $user ) { $cfg['user'] = $user; }
			if ( '' !== $pass ) {
				if ( strlen( $pass ) < 16 ) { $msg = 'Password must be at least 16 characters. Nothing saved.'; }
				else { $cfg['pass_hash'] = wp_hash_password( $pass ); }
			}
			if ( ! $msg ) { update_option( DHB_KW_OPT, $cfg, false ); $msg = 'Saved.'; }
		}
		if ( isset( $_POST['dhb_kw_clear'] ) && check_admin_referer( 'dhb_kw_save' ) ) { delete_option( DHB_KW_LOG ); $msg = 'Log cleared.'; }
		if ( isset( $_POST['dhb_kw_reprocess'] ) && check_admin_referer( 'dhb_kw_save' ) ) {
			$j = json_decode( (string) get_option( DHB_KW_LAST, '' ), true );
			$n = ( is_array( $j ) && ! empty( $j['data']['inventory_counts'] ) ) ? dhb_kw_ingest( $j['data']['inventory_counts'] ) : 0;
			delete_transient( 'dhb_av_v1' );
			$msg = 'Re-processed last payload: ' . $n . ' unit-nights stored.';
		}
		$cfg = get_option( DHB_KW_OPT, array() );
		$log = get_option( DHB_KW_LOG, array() );
		echo '<div class="wrap"><h1>DHB Kwentra webhook</h1>';
		if ( $msg ) { echo '<div class="notice notice-info"><p>' . esc_html( $msg ) . '</p></div>'; }
		echo '<p><b>Webhook URL</b> (paste in Kwentra → Settings → Integrations → Webhooks):<br><code style="font-size:14px">' . esc_html( rest_url( 'dhb/v1/kwentra' ) ) . '</code></p>';
		echo '<p>Kwentra settings: Authentication = <b>Basic Authentication</b>, Data Type = <b>Availability Data</b> only. Use the same username and password as below.</p>';
		echo '<form method="post">';
		wp_nonce_field( 'dhb_kw_save' );
		echo '<table class="form-table"><tr><th>Username</th><td><input name="dhb_kw_user" class="regular-text" autocomplete="off" value="' . esc_attr( $cfg['user'] ?? '' ) . '"></td></tr>';
		echo '<tr><th>Password</th><td><input name="dhb_kw_pass" type="password" class="regular-text" autocomplete="new-password" placeholder="' . ( empty( $cfg['pass_hash'] ) ? 'not set' : 'set (leave empty to keep)' ) . '"><p class="description">At least 16 characters. Only a hash is stored; nobody can read it back.</p></td></tr></table>';
		submit_button( 'Save', 'primary', 'dhb_kw_save' );
		echo '</form>';
		$inv = get_option( 'dhb_kwentra_inv', array() );
		$cnt = 0;
		foreach ( (array) $inv as $dates ) { $cnt += count( (array) $dates ); }
		echo '<h2>Stored Kwentra availability</h2><p>' . count( (array) $inv ) . ' units · ' . $cnt . ' unit-nights · updated ' . esc_html( get_option( 'dhb_kwentra_inv_time', '—' ) ) . '</p>';
		echo '<form method="post">';
		wp_nonce_field( 'dhb_kw_save' );
		submit_button( 'Re-process last payload', 'secondary', 'dhb_kw_reprocess', false );
		echo '</form>';
		echo '<h2>Last deliveries</h2><p>Last accepted: ' . esc_html( get_option( 'dhb_kwentra_last_time', '—' ) ) . '</p>';
		if ( $log ) {
			echo '<table class="widefat striped"><thead><tr><th>Time</th><th>From</th><th>Bytes</th><th>Status</th><th>Top-level keys / preview</th></tr></thead><tbody>';
			foreach ( $log as $l ) {
				echo '<tr><td>' . esc_html( $l['t'] ?? '' ) . '</td><td>' . esc_html( $l['ip'] ?? '' ) . '</td><td>' . esc_html( $l['bytes'] ?? '' ) . '</td><td>' . esc_html( $l['status'] ?? '' ) . '</td><td><code>' . esc_html( $l['keys'] ?? '' ) . '</code>' . ( ! empty( $l['preview'] ) ? '<details><summary>preview</summary><pre style="white-space:pre-wrap;max-height:300px;overflow:auto">' . esc_html( $l['preview'] ) . '</pre></details>' : '' ) . '</td></tr>';
			}
			echo '</tbody></table>';
			echo '<form method="post" style="margin-top:10px">';
			wp_nonce_field( 'dhb_kw_save' );
			submit_button( 'Clear log', 'secondary', 'dhb_kw_clear', false );
			echo '</form>';
		} else {
			echo '<p>Nothing received yet.</p>';
		}
		echo '</div>';
	} );
} );
