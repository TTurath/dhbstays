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
		'supports'        => array( 'title' ),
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
			// dates: real calendar dates, year within last year .. +2, departure after arrival.
			// A bad date never rejects the lead: it is cleared and the typed value is kept in the message for the team.
			$yr  = (int) current_time( 'Y' );
			$bad = array();
			foreach ( array( 'checkin', 'checkout' ) as $k ) {
				if ( '' === $f[ $k ] ) { continue; }
				$ok = preg_match( '/^(\d{4})-(\d{2})-(\d{2})$/', $f[ $k ], $m )
					&& checkdate( (int) $m[2], (int) $m[3], (int) $m[1] )
					&& (int) $m[1] >= $yr - 1 && (int) $m[1] <= $yr + 2;
				if ( ! $ok ) { $bad[] = $k . ' typed as ' . $f[ $k ]; $f[ $k ] = ''; }
			}
			if ( $f['checkin'] && $f['checkout'] && $f['checkout'] <= $f['checkin'] ) {
				$bad[] = 'departure ' . $f['checkout'] . ' is not after arrival ' . $f['checkin'];
				$f['checkout'] = '';
			}
			if ( $bad ) {
				$f['message'] = trim( $f['message'] . "\n[Dates need checking with the guest: " . implode( '; ', $bad ) . ']' );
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

// ---------------------------------------------------------------------------------------------
// Lead outcome tracking (14 Dec 2026): status, booked value, lost reason + a results summary.
// Status meta: lead_status = new | contacted | booked | lost | test. Value meta: lead_value_usd, lead_nights.
// ---------------------------------------------------------------------------------------------
if ( ! function_exists( 'dhb_lead_statuses' ) ) {
	function dhb_lead_statuses() {
		return array( 'new' => 'New', 'contacted' => 'Contacted', 'booked' => 'Booked', 'lost' => 'Lost', 'test' => 'Test / spam' );
	}
	function dhb_lead_lost_reasons() {
		return array( '' => '—', 'no_reply' => 'Guest did not reply', 'price' => 'Price', 'dates' => 'No apartment for the dates', 'elsewhere' => 'Booked elsewhere / OTA', 'changed' => 'Changed plans', 'other' => 'Other' );
	}
	function dhb_lead_src_group( $id ) {
		$g   = function ( $k ) use ( $id ) { return strtolower( (string) get_post_meta( $id, 'lead_' . $k, true ) ); };
		$src = $g( 'utm_source' ); $med = $g( 'utm_medium' ); $cmp = $g( 'utm_campaign' ); $ref = $g( 'referrer' );
		if ( 'openstay' === $src ) { return 'Openstay creators'; }
		if ( $g( 'gclid' ) || 'cpc' === $med ) { return 'Google Ads'; }
		if ( false !== strpos( $cmp, 'gbp' ) || false !== strpos( $med, 'gbp' ) ) { return 'Google Maps profile'; }
		if ( false !== strpos( $src . $ref, 'chatgpt' ) || false !== strpos( $src . $ref, 'openai' ) ) { return 'ChatGPT / AI'; }
		if ( false !== strpos( $src . $ref, 'perplexity' ) || false !== strpos( $src . $ref, 'gemini' ) || false !== strpos( $src . $ref, 'copilot' ) ) { return 'ChatGPT / AI'; }
		if ( $g( 'fbclid' ) || preg_match( '/facebook|instagram|fb\.|ig\./', $src . $ref ) ) { return 'Facebook / Instagram'; }
		if ( preg_match( '/wa\.me|whatsapp|wl\.co/', $src . $ref ) ) { return 'WhatsApp link'; }
		if ( false !== strpos( $src . $ref, 'google' ) ) { return 'Google search'; }
		if ( false !== strpos( $src . $ref, 'bing' ) ) { return 'Bing'; }
		if ( $src ) { return $src; }
		return $ref ? 'Other website' : 'Direct';
	}
}

add_action( 'add_meta_boxes_dhb_lead', function ( $post ) {
	add_meta_box( 'dhb_lead_outcome', 'Outcome (fill after you reply)', function ( $post ) {
		wp_nonce_field( 'dhb_lead_outcome', 'dhb_lead_outcome_nonce' );
		$st  = get_post_meta( $post->ID, 'lead_status', true ) ?: 'new';
		$val = get_post_meta( $post->ID, 'lead_value_usd', true );
		$nts = get_post_meta( $post->ID, 'lead_nights', true );
		$lr  = get_post_meta( $post->ID, 'lead_lost_reason', true );
		$nt  = get_post_meta( $post->ID, 'lead_note', true );
		echo '<p><label><b>Status</b><br><select name="dhb_lead_status" style="width:100%">';
		foreach ( dhb_lead_statuses() as $k => $l ) { echo '<option value="' . esc_attr( $k ) . '"' . selected( $st, $k, false ) . '>' . esc_html( $l ) . '</option>'; }
		echo '</select></label></p>';
		echo '<p><label><b>Booked value (USD, room revenue)</b><br><input type="number" min="0" step="1" name="dhb_lead_value_usd" value="' . esc_attr( $val ) . '" style="width:100%"></label></p>';
		echo '<p><label><b>Nights booked</b><br><input type="number" min="0" step="1" name="dhb_lead_nights" value="' . esc_attr( $nts ) . '" style="width:100%"></label></p>';
		echo '<p><label><b>If lost, why?</b><br><select name="dhb_lead_lost_reason" style="width:100%">';
		foreach ( dhb_lead_lost_reasons() as $k => $l ) { echo '<option value="' . esc_attr( $k ) . '"' . selected( $lr, $k, false ) . '>' . esc_html( $l ) . '</option>'; }
		echo '</select></label></p>';
		echo '<p><label><b>Note</b> (Kwentra booking no., etc.)<br><textarea name="dhb_lead_note" rows="3" style="width:100%">' . esc_textarea( $nt ) . '</textarea></label></p>';
		$ch = get_post_meta( $post->ID, 'lead_status_changed', true );
		if ( $ch ) { echo '<p class="description">Last status change: ' . esc_html( $ch ) . '</p>'; }
	}, 'dhb_lead', 'side', 'high' );

	add_meta_box( 'dhb_lead_details', 'Lead details', function ( $post ) {
		$labels = array( 'name' => 'Name', 'phone' => 'Phone', 'email' => 'Email', 'checkin' => 'Arrival', 'checkout' => 'Departure', 'guests' => 'Guests', 'type' => 'Apartment type', 'unit' => 'Unit', 'message' => 'Message', 'lang' => 'Language', 'page' => 'Page', 'utm_source' => 'utm_source', 'utm_medium' => 'utm_medium', 'utm_campaign' => 'utm_campaign', 'utm_term' => 'utm_term', 'utm_content' => 'utm_content', 'gclid' => 'gclid', 'fbclid' => 'fbclid', 'referrer' => 'Referrer', 'landing' => 'Landing page' );
		echo '<table class="widefat striped"><tbody>';
		foreach ( $labels as $k => $l ) {
			$v = (string) get_post_meta( $post->ID, 'lead_' . $k, true );
			if ( '' === $v ) { continue; }
			$cell = nl2br( esc_html( $v ) );
			if ( 'phone' === $k ) { $d = preg_replace( '/\D+/', '', $v ); if ( $d ) { $cell .= ' · <a href="https://wa.me/' . esc_attr( $d ) . '" target="_blank" rel="noopener">Open WhatsApp</a>'; } }
			if ( 'email' === $k && is_email( $v ) ) { $cell = '<a href="mailto:' . esc_attr( $v ) . '">' . esc_html( $v ) . '</a>'; }
			echo '<tr><th style="width:160px">' . esc_html( $l ) . '</th><td>' . $cell . '</td></tr>';
		}
		echo '<tr><th>Source group</th><td>' . esc_html( dhb_lead_src_group( $post->ID ) ) . '</td></tr>';
		echo '<tr><th>Received</th><td>' . esc_html( get_the_date( 'Y-m-d H:i', $post ) ) . '</td></tr>';
		echo '</tbody></table>';
	}, 'dhb_lead', 'normal', 'high' );
} );

add_action( 'save_post_dhb_lead', function ( $id ) {
	if ( ! isset( $_POST['dhb_lead_outcome_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['dhb_lead_outcome_nonce'] ) ), 'dhb_lead_outcome' ) ) { return; }
	if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) { return; }
	if ( ! current_user_can( 'edit_post', $id ) ) { return; }
	$st = isset( $_POST['dhb_lead_status'] ) ? sanitize_key( wp_unslash( $_POST['dhb_lead_status'] ) ) : 'new';
	if ( ! isset( dhb_lead_statuses()[ $st ] ) ) { $st = 'new'; }
	if ( get_post_meta( $id, 'lead_status', true ) !== $st ) { update_post_meta( $id, 'lead_status_changed', current_time( 'Y-m-d H:i' ) ); }
	update_post_meta( $id, 'lead_status', $st );
	$val = isset( $_POST['dhb_lead_value_usd'] ) ? max( 0, (int) $_POST['dhb_lead_value_usd'] ) : 0;
	$nts = isset( $_POST['dhb_lead_nights'] ) ? max( 0, (int) $_POST['dhb_lead_nights'] ) : 0;
	$val ? update_post_meta( $id, 'lead_value_usd', $val ) : delete_post_meta( $id, 'lead_value_usd' );
	$nts ? update_post_meta( $id, 'lead_nights', $nts ) : delete_post_meta( $id, 'lead_nights' );
	$lr = isset( $_POST['dhb_lead_lost_reason'] ) ? sanitize_key( wp_unslash( $_POST['dhb_lead_lost_reason'] ) ) : '';
	if ( ! isset( dhb_lead_lost_reasons()[ $lr ] ) ) { $lr = ''; }
	$lr ? update_post_meta( $id, 'lead_lost_reason', $lr ) : delete_post_meta( $id, 'lead_lost_reason' );
	$nt = isset( $_POST['dhb_lead_note'] ) ? sanitize_textarea_field( wp_unslash( $_POST['dhb_lead_note'] ) ) : '';
	$nt ? update_post_meta( $id, 'lead_note', mb_substr( $nt, 0, 500 ) ) : delete_post_meta( $id, 'lead_note' );
} );

// list columns: add Status + Value (keeps the existing columns from above)
add_filter( 'manage_dhb_lead_posts_columns', function ( $c ) {
	$out = array();
	foreach ( $c as $k => $v ) { $out[ $k ] = $v; if ( 'title' === $k ) { $out['status'] = 'Status'; $out['value'] = 'Booked'; } }
	return $out;
}, 20 );
add_action( 'manage_dhb_lead_posts_custom_column', function ( $col, $id ) {
	if ( 'status' === $col ) {
		$st = get_post_meta( $id, 'lead_status', true ) ?: 'new';
		$cl = array( 'new' => '#b45309', 'contacted' => '#1d4ed8', 'booked' => '#15803d', 'lost' => '#6b7280', 'test' => '#9ca3af' );
		echo '<span style="display:inline-block;padding:2px 8px;border-radius:9999px;color:#fff;font-weight:600;background:' . esc_attr( $cl[ $st ] ?? '#6b7280' ) . '">' . esc_html( dhb_lead_statuses()[ $st ] ?? $st ) . '</span>';
		$lr = get_post_meta( $id, 'lead_lost_reason', true );
		if ( 'lost' === $st && $lr ) { echo '<br><small>' . esc_html( dhb_lead_lost_reasons()[ $lr ] ?? $lr ) . '</small>'; }
	}
	if ( 'value' === $col ) {
		$v = (int) get_post_meta( $id, 'lead_value_usd', true ); $n = (int) get_post_meta( $id, 'lead_nights', true );
		echo $v ? '$' . esc_html( number_format( $v ) ) . ( $n ? ' · ' . (int) $n . ' n' : '' ) : '—';
	}
}, 10, 2 );

// filter by status
add_action( 'restrict_manage_posts', function ( $pt ) {
	if ( 'dhb_lead' !== $pt ) { return; }
	$cur = isset( $_GET['lead_status'] ) ? sanitize_key( wp_unslash( $_GET['lead_status'] ) ) : '';
	echo '<select name="lead_status"><option value="">All statuses</option>';
	foreach ( dhb_lead_statuses() as $k => $l ) { echo '<option value="' . esc_attr( $k ) . '"' . selected( $cur, $k, false ) . '>' . esc_html( $l ) . '</option>'; }
	echo '</select>';
} );
add_action( 'pre_get_posts', function ( $q ) {
	if ( ! is_admin() || ! $q->is_main_query() || 'dhb_lead' !== $q->get( 'post_type' ) || empty( $_GET['lead_status'] ) ) { return; }
	$st = sanitize_key( wp_unslash( $_GET['lead_status'] ) );
	if ( 'new' === $st ) {
		$q->set( 'meta_query', array( 'relation' => 'OR', array( 'key' => 'lead_status', 'value' => 'new' ), array( 'key' => 'lead_status', 'compare' => 'NOT EXISTS' ) ) );
	} else {
		$q->set( 'meta_key', 'lead_status' ); $q->set( 'meta_value', $st );
	}
} );

// results summary above the list: conversion and booked value by source (test/spam excluded)
add_action( 'admin_notices', function () {
	$s = function_exists( 'get_current_screen' ) ? get_current_screen() : null;
	if ( ! $s || 'edit-dhb_lead' !== $s->id ) { return; }
	$days = isset( $_GET['dhb_days'] ) ? max( 0, (int) $_GET['dhb_days'] ) : 30;
	$args = array( 'post_type' => 'dhb_lead', 'post_status' => array( 'private', 'publish' ), 'posts_per_page' => -1, 'fields' => 'ids', 'no_found_rows' => true );
	if ( $days ) { $args['date_query'] = array( array( 'after' => $days . ' days ago', 'inclusive' => true ) ); }
	$rows = array(); $tot = array( 'leads' => 0, 'open' => 0, 'booked' => 0, 'lost' => 0, 'usd' => 0 );
	foreach ( get_posts( $args ) as $id ) {
		$st = get_post_meta( $id, 'lead_status', true ) ?: 'new';
		if ( 'test' === $st ) { continue; }
		$g = dhb_lead_src_group( $id );
		if ( ! isset( $rows[ $g ] ) ) { $rows[ $g ] = array( 'leads' => 0, 'open' => 0, 'booked' => 0, 'lost' => 0, 'usd' => 0 ); }
		foreach ( array( &$rows[ $g ], &$tot ) as &$r ) {
			$r['leads']++;
			if ( 'booked' === $st ) { $r['booked']++; $r['usd'] += (int) get_post_meta( $id, 'lead_value_usd', true ); }
			elseif ( 'lost' === $st ) { $r['lost']++; }
			else { $r['open']++; }
		}
		unset( $r );
	}
	uasort( $rows, function ( $a, $b ) { return $b['leads'] <=> $a['leads']; } );
	$pct  = function ( $r ) { $d = $r['booked'] + $r['lost']; return $d ? round( 100 * $r['booked'] / $d ) . '%' : '—'; };
	$base = admin_url( 'edit.php?post_type=dhb_lead' );
	echo '<div class="notice notice-info" style="padding:12px 16px"><p style="margin:0 0 8px"><b>Lead results</b> · ';
	foreach ( array( 30 => 'Last 30 days', 90 => 'Last 90 days', 0 => 'All time' ) as $d => $l ) {
		echo $d === $days ? '<b>' . esc_html( $l ) . '</b> · ' : '<a href="' . esc_url( add_query_arg( 'dhb_days', $d, $base ) ) . '">' . esc_html( $l ) . '</a> · ';
	}
	echo 'Win rate = booked ÷ (booked + lost). Set each lead to Booked or Lost after you reply.</p>';
	echo '<table class="widefat striped" style="max-width:760px"><thead><tr><th>Source</th><th>Leads</th><th>Still open</th><th>Booked</th><th>Lost</th><th>Win rate</th><th>Booked value</th></tr></thead><tbody>';
	foreach ( $rows as $g => $r ) {
		echo '<tr><td>' . esc_html( $g ) . '</td><td>' . (int) $r['leads'] . '</td><td>' . (int) $r['open'] . '</td><td>' . (int) $r['booked'] . '</td><td>' . (int) $r['lost'] . '</td><td>' . esc_html( $pct( $r ) ) . '</td><td>$' . esc_html( number_format( $r['usd'] ) ) . '</td></tr>';
	}
	echo '<tr style="font-weight:600"><td>Total</td><td>' . (int) $tot['leads'] . '</td><td>' . (int) $tot['open'] . '</td><td>' . (int) $tot['booked'] . '</td><td>' . (int) $tot['lost'] . '</td><td>' . esc_html( $pct( $tot ) ) . '</td><td>$' . esc_html( number_format( $tot['usd'] ) ) . '</td></tr>';
	echo '</tbody></table></div>';
} );
