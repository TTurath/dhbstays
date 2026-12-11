// DHB - Downtown availability endpoint (read-only)
// WPCode PHP snippet, location: Run Everywhere.
// GET /wp-json/dhb/v1/availability -> booked nights per unit code, from WP Rentals "booking_dates"
// (includes OTA iCal imports). No guest names, prices or booking ids are returned.
add_action( 'rest_api_init', function () {
	register_rest_route( 'dhb/v1', '/availability', array(
		'methods'             => 'GET',
		'permission_callback' => '__return_true',
		'callback'            => function ( WP_REST_Request $req ) {
			$fresh = $req->get_param( 'fresh' ) && current_user_can( 'edit_posts' );
			$out   = $fresh ? false : get_transient( 'dhb_av_v1' );
			if ( ! $out ) {
				$tz    = wp_timezone();
				$today = new DateTime( 'today', $tz );
				$from  = $today->format( 'Y-m-d' );
				$to    = ( clone $today )->modify( '+400 days' )->format( 'Y-m-d' );
				$units = array();
				$unmapped = 0;
				$ids = get_posts( array( 'post_type' => 'estate_property', 'post_status' => 'publish', 'numberposts' => -1, 'fields' => 'ids' ) );
				foreach ( $ids as $id ) {
					// unit code is the last token of the title, e.g. "… – G102" or "… – B207"
					if ( ! preg_match( '/\b([BG])\s*-?\s*(\d{3})\s*$/u', get_the_title( $id ), $m ) ) { $unmapped++; continue; }
					$code   = $m[1] . '-' . $m[2];
					$nights = array();
					$bd     = get_post_meta( $id, 'booking_dates', true );
					if ( is_array( $bd ) ) {
						foreach ( array_keys( $bd ) as $ts ) {
							if ( ! is_numeric( $ts ) ) { continue; }
							$d = wp_date( 'Y-m-d', (int) $ts, $tz );
							if ( $d >= $from && $d <= $to ) { $nights[ $d ] = 1; }
						}
					}
					$nights = array_keys( $nights );
					sort( $nights );
					// compress consecutive nights into [first, last] ranges
					$ranges = array();
					foreach ( $nights as $d ) {
						$n = count( $ranges );
						if ( $n && date( 'Y-m-d', strtotime( $ranges[ $n - 1 ][1] . ' +1 day' ) ) === $d ) { $ranges[ $n - 1 ][1] = $d; }
						else { $ranges[] = array( $d, $d ); }
					}
					$units[ $code ] = $ranges;
				}
				ksort( $units );
				// Kwentra PMS (webhook "DHB - Kwentra webhook receiver"): per unit, nights covered by Kwentra data (c)
				// and the covered nights that are booked (b = no channel reports a free unit). Covered nights override WP Rentals.
				$kw  = array();
				$inv = get_option( 'dhb_kwentra_inv', array() );
				$rng = function ( $days ) {
					$r = array();
					foreach ( $days as $d ) {
						$n = count( $r );
						if ( $n && date( 'Y-m-d', strtotime( $r[ $n - 1 ][1] . ' +1 day' ) ) === $d ) { $r[ $n - 1 ][1] = $d; } else { $r[] = array( $d, $d ); }
					}
					return $r;
				};
				foreach ( (array) $inv as $code => $dates ) {
					ksort( $dates );
					$cov = array(); $bk = array();
					foreach ( $dates as $d => $chs ) {
						if ( $d < $from || $d > $to || ! is_array( $chs ) || ! $chs ) { continue; }
						$cov[] = $d;
						if ( max( $chs ) <= 0 ) { $bk[] = $d; }
					}
					if ( $cov ) { $kw[ $code ] = array( 'c' => $rng( $cov ), 'b' => $rng( $bk ) ); }
				}
				ksort( $kw );
				$out = array( 'v' => 2, 'updated' => current_time( 'c' ), 'from' => $from, 'to' => $to, 'units' => $units, 'kw' => $kw, 'kw_updated' => get_option( 'dhb_kwentra_inv_time', '' ), 'unmapped' => $unmapped );
				set_transient( 'dhb_av_v1', $out, 10 * MINUTE_IN_SECONDS );
			}
			$res = rest_ensure_response( $out );
			do_action( 'litespeed_control_set_ttl', 300 ); // LiteSpeed page cache: 5 min, not the site-wide 10 h
			$res->header( 'X-LiteSpeed-Cache-Control', 'public,max-age=300' );
			$res->header( 'Cache-Control', 'public, max-age=300' );
			$res->header( 'Access-Control-Allow-Origin', '*' );
			return $res;
		},
	) );
} );
