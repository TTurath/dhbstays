// DHB - Website leads (Downtown page form)
// WPCode PHP snippet, location: Run Everywhere.
// POST /wp-json/dhb/v1/lead  -> saves a private "DHB Lead" (wp-admin > DHB Leads) and emails dhbstayss@outlook.com.
// Spam protection: honeypot field, minimum fill time, 6 requests / hour / IP. No payment or ID data is collected.

if ( ! defined( 'DHB_LEAD_TO' ) ) {
	define( 'DHB_LEAD_TO', 'dhbstayss@outlook.com' );
}

add_action( 'init', function () {
	register_post_type( 'dhb_lead', array(
		'labels'          => array( 'name' => 'DHB Leads', 'singular_name' => 'DHB Lead', 'menu_name' => 'DHB Leads' ),
		'public'          => false,
		'show_ui'         => true,
		'show_in_menu'    => true,
		'menu_icon'       => 'dashicons-megaphone',
		'menu_position'   => 26,
		'supports'        => array( 'title', 'custom-fields' ),
		'capability_type' => 'post',
		'capabilities'    => array( 'create_posts' => 'do_not_allow' ),
		'map_meta_cap'    => true,
		'show_in_rest'    => false,
	) );
} );

if ( ! function_exists( 'dhb_lead_fields' ) ) {
	function dhb_lead_fields() {
		return array( 'name', 'phone', 'email', 'checkin', 'checkout', 'guests', 'type', 'unit', 'message', 'lang', 'page',
			'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'gclid', 'fbclid', 'referrer', 'landing' );
	}
}

add_action( 'rest_api_init', function () {
	register_rest_route( 'dhb/v1', '/lead', array(
		'methods'             => 'POST',
		'permission_callback' => '__return_true',
		'callback'            => function ( WP_REST_Request $req ) {
			$p  = $req->get_json_params();
			if ( ! is_array( $p ) ) { $p = $req->get_body_params(); }
			$ip = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
			// honeypot + minimum fill time (3 s)
			if ( ! empty( $p['website'] ) || ( isset( $p['t'] ) && (int) $p['t'] > 0 && (int) $p['t'] < 3000 ) ) {
				return new WP_REST_Response( array( 'ok' => true ), 200 );
			}
			$rk = 'dhb_lead_rl_' . md5( $ip );
			$rc = (int) get_transient( $rk );
			if ( $rc >= 6 ) { return new WP_REST_Response( array( 'ok' => false, 'error' => 'rate_limited' ), 429 ); }
			set_transient( $rk, $rc + 1, HOUR_IN_SECONDS );

			$f = array();
			foreach ( dhb_lead_fields() as $k ) {
				$v = isset( $p[ $k ] ) ? (string) $p[ $k ] : '';
				$f[ $k ] = 'message' === $k ? sanitize_textarea_field( mb_substr( $v, 0, 1000 ) ) : sanitize_text_field( mb_substr( $v, 0, 200 ) );
			}
			$f['email'] = sanitize_email( $f['email'] );
			$digits     = preg_replace( '/\D+/', '', $f['phone'] );
			if ( '' === $f['name'] || strlen( $digits ) < 8 ) {
				return new WP_REST_Response( array( 'ok' => false, 'error' => 'missing_fields' ), 400 );
			}
			foreach ( array( 'checkin', 'checkout' ) as $k ) {
				if ( $f[ $k ] && ! preg_match( '/^\d{4}-\d{2}-\d{2}$/', $f[ $k ] ) ) { $f[ $k ] = ''; }
			}
			$title = $f['name'] . ' · ' . ( $f['type'] ?: 'Downtown' ) . ( $f['checkin'] ? ' · ' . $f['checkin'] . ' → ' . $f['checkout'] : '' );
			$id    = wp_insert_post( array( 'post_type' => 'dhb_lead', 'post_status' => 'private', 'post_title' => $title ), true );
			if ( is_wp_error( $id ) ) { return new WP_REST_Response( array( 'ok' => false, 'error' => 'save_failed' ), 500 ); }
			foreach ( $f as $k => $v ) { if ( '' !== $v ) { update_post_meta( $id, 'lead_' . $k, $v ); } }
			update_post_meta( $id, 'lead_status', 'new' );

			$lines = array();
			foreach ( $f as $k => $v ) { if ( '' !== $v ) { $lines[] = str_pad( $k, 13 ) . ': ' . $v; } }
			$lines[] = '';
			$lines[] = 'Open in wp-admin: ' . admin_url( 'post.php?post=' . $id . '&action=edit' );
			$headers = array( 'Content-Type: text/plain; charset=UTF-8' );
			if ( is_email( $f['email'] ) ) { $headers[] = 'Reply-To: ' . $f['name'] . ' <' . $f['email'] . '>'; }
			$mailed = wp_mail( DHB_LEAD_TO, '[DHB lead] ' . $title, implode( "\n", $lines ), $headers );
			update_post_meta( $id, 'lead_mailed', $mailed ? 'yes' : 'no' );

			return new WP_REST_Response( array( 'ok' => true, 'id' => $id ), 200 );
		},
	) );
} );

// wp-admin list: useful columns
add_filter( 'manage_dhb_lead_posts_columns', function ( $c ) {
	return array( 'cb' => $c['cb'], 'title' => 'Lead', 'phone' => 'Phone / WhatsApp', 'dates' => 'Dates', 'src' => 'Source', 'date' => 'Received' );
} );
add_action( 'manage_dhb_lead_posts_custom_column', function ( $col, $id ) {
	$g = function ( $k ) use ( $id ) { return (string) get_post_meta( $id, 'lead_' . $k, true ); };
	if ( 'phone' === $col ) { $d = preg_replace( '/\D+/', '', $g( 'phone' ) ); echo esc_html( $g( 'phone' ) ) . ( $d ? ' · <a href="https://wa.me/' . esc_attr( $d ) . '" target="_blank" rel="noopener">WhatsApp</a>' : '' ); }
	if ( 'dates' === $col ) { echo esc_html( trim( $g( 'checkin' ) . ' → ' . $g( 'checkout' ), ' →' ) . ( $g( 'guests' ) ? ' · ' . $g( 'guests' ) . ' guests' : '' ) ); }
	if ( 'src' === $col ) { echo esc_html( trim( $g( 'utm_source' ) . ' / ' . $g( 'utm_medium' ) . ' ' . $g( 'utm_campaign' ), ' /' ) ?: ( $g( 'gclid' ) ? 'google ads' : ( $g( 'referrer' ) ?: 'direct' ) ) ); }
}, 10, 2 );
