/**
 * DHB - Send old WPRentals archive pages to the new pages (301) and drop them from the Yoast sitemap.
 * Why: /advanced-search/, /action/*, /listings/*, /area/*, /city/* are old theme archives that Google
 * still lists. They show old prices (studio USD 35/night) and are slow. Guests should land on the
 * new pages instead. Works for English and /ar/ URLs. Unit pages (/properties/<unit>/) are untouched.
 */
add_action( 'template_redirect', function () {
	if ( is_admin() || wp_doing_ajax() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}
	$path = (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH );
	$lang = '';
	if ( preg_match( '#^/ar(/|$)#', $path ) ) {
		$lang = '/ar';
		$path = substr( $path, 3 );
		if ( '' === $path ) {
			$path = '/';
		}
	}
	$villa = '/properties/dhb-stays-3br-pyramids-view-villa-at-hadayek-al-ahram/';
	$map   = array(
		'/properties/dhb-stays-3br-pyramids-view-villa-at-hadayek-al-ahram-2/' => $villa,
		'/advanced-search/'                   => '/properties/',
		'/action/studio/'                     => '/downtown-cairo/studios/',
		'/action/1-br/'                       => '/downtown-cairo/one-bedroom-apartments/',
		'/action/2-br/'                       => '/downtown-cairo/two-bedroom-apartments/',
		'/action/entire-villa/'               => $villa,
		'/action/'                            => '/properties/',
		'/listings/entire-villa/'             => $villa,
		'/listings/'                          => '/properties/',
		'/area/downtown-marouf-cairo/'        => '/downtown-cairo/',
		'/area/nile-corniche-boulaq/'         => '/properties/?loc=stregis',
		'/area/giza-pyramids-hadayek-alahram/' => $villa,
		'/area/nile-corniche-maadi/'          => '/properties/hilton-maadi-urban-apartment/',
		'/area/'                              => '/properties/',
		'/city/'                              => '/properties/',
	);
	foreach ( $map as $from => $to ) {
		if ( 0 === strpos( $path . ( '/' === substr( $path, -1 ) ? '' : '/' ), $from ) ) {
			wp_safe_redirect( untrailingslashit( get_option( 'home' ) ) . $lang . $to, 301, 'DHB' );
			exit;
		}
	}
}, 1 );

add_filter( 'wpseo_sitemap_exclude_taxonomy', function ( $exclude, $taxonomy ) {
	$old = array( 'property_category', 'property_action_category', 'property_city', 'property_area' );
	return in_array( $taxonomy, $old, true ) ? true : $exclude;
}, 10, 2 );
