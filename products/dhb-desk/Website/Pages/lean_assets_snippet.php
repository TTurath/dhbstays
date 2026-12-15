// DHB - Lean assets on our custom pages (speed)
// WPCode PHP snippet, location: Run Everywhere.
// Our pages (home, /openstay/, /downtown-cairo/, services, about, contact, /properties/, unit pages) are self-contained
// HTML that loads its own GSAP/Lenis. The WP Rentals theme + WooCommerce + Elementor addons still enqueue ~80 scripts and
// ~50 stylesheets on them. On those pages only, keep an allowlist (GA4 via Site Kit, Chaty WhatsApp button) and drop the rest.
// Rollback: deactivate this snippet, or add ?dhb_full=1 to any URL to see the page with every asset (for checks).

if ( ! function_exists( 'dhb_is_lean_page' ) ) {
	function dhb_is_lean_page() {
		static $lean = null;
		if ( null !== $lean ) { return $lean; }
		$lean = false;
		if ( is_admin() || wp_doing_ajax() || is_customize_preview() || isset( $_GET['dhb_full'] ) || isset( $_GET['elementor-preview'] ) ) { return $lean; }
		if ( is_user_logged_in() && isset( $_GET['preview'] ) ) { return $lean; }
		if ( is_singular( 'page' ) ) {
			$p = get_queried_object();
			if ( $p && 'elementor_canvas' === get_page_template_slug( $p ) && false !== strpos( (string) $p->post_content, 'data-no-translation' ) && false !== strpos( (string) $p->post_content, '<!-- wp:html' ) ) {
				$lean = true;
			}
		}
		if ( ! $lean && function_exists( 'dhb_props_takeover' ) && is_post_type_archive( 'estate_property' ) && ! is_paged() && dhb_props_takeover() ) {
			$lean = true;
		}
		if ( ! $lean && defined( 'DHB_UNIT_PAGE' ) && DHB_UNIT_PAGE && is_singular( 'estate_property' ) && ! isset( $_GET['classic'] ) ) {
			$lean = true;
		}
		return $lean;
	}
}

if ( ! function_exists( 'dhb_lean_dequeue' ) ) {
	function dhb_lean_dequeue() {
		if ( ! dhb_is_lean_page() ) { return; }
		$keep_js  = array( 'google_gtagjs', 'chaty-front-end', 'admin-bar' );
		// signed-in editors see the WP toolbar: keep its styles, or "Skip to toolbar" and the bare menu show over the page
		$keep_css = array( 'chaty-front-css', 'admin-bar', 'dashicons' );
		$js = wp_scripts();
		foreach ( (array) $js->queue as $h ) {
			if ( ! in_array( $h, $keep_js, true ) ) { wp_dequeue_script( $h ); }
		}
		$css = wp_styles();
		foreach ( (array) $css->queue as $h ) {
			if ( ! in_array( $h, $keep_css, true ) ) { wp_dequeue_style( $h ); }
		}
	}
}
add_action( 'wp_enqueue_scripts', 'dhb_lean_dequeue', PHP_INT_MAX );
add_action( 'wp_print_styles', 'dhb_lean_dequeue', 1 );
add_action( 'wp_print_scripts', 'dhb_lean_dequeue', 1 );
add_action( 'wp_print_footer_scripts', 'dhb_lean_dequeue', 1 );

add_action( 'template_redirect', function () {
	if ( ! dhb_is_lean_page() ) { return; }
	// emoji detection script + styles
	remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
	remove_action( 'wp_print_styles', 'print_emoji_styles' );
	remove_action( 'wp_enqueue_scripts', 'wp_enqueue_emoji_styles' );
	remove_action( 'wp_footer', 'wp_print_emoji_detection_script' );
	// block-editor global styles + SVG filters (not used by our pages)
	remove_action( 'wp_enqueue_scripts', 'wp_enqueue_global_styles' );
	remove_action( 'wp_footer', 'wp_enqueue_global_styles', 1 );
	remove_action( 'wp_body_open', 'wp_global_styles_render_svg_filters' );
	// strip what is printed directly instead of enqueued (Site Kit "Sign in with Google", Slider Revolution bootstrap, theme data)
	ob_start( function ( $html ) {
		if ( ! is_string( $html ) || false === stripos( $html, '</html>' ) ) { return $html; }
		$out = $html;
		$out = preg_replace( '#<!-- Sign in with Google button added by Site Kit -->.*?<!-- End Sign in with Google button added by Site Kit -->#s', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*src=["\']https://accounts\.google\.com/gsi/client["\'][^>]*></script>#i', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*data-siwg-config=.*?</script>#is', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*src=["\'][^"\']*sign-in-with-google[^"\']*["\'][^>]*></script>#i', '', $out ) ?? $out;
		$out = preg_replace( '#<script(?![^>]*\bsrc=)[^>]*>\s*window\._tpt\s*\?\?=.*?</script>#is', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*(?:id=["\'](?:search-filter-[^"\']*|wp-emoji-settings)["\'])[^>]*>.*?</script>#is', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*type=["\']module["\'][^>]*>[^<]*script\#wp-emoji-settings.*?</script>#is', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*id=["\']tmpl-[^"\']*["\'][^>]*>.*?</script>#is', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*>\s*window\.searchAndFilter[^<]*</script>#is', '', $out ) ?? $out;
		$out = preg_replace( '#<script[^>]*>\s*SR7\..*?</script>#is', '', $out ) ?? $out;
		// theme markup that only the theme CSS kept hidden (login/register modals, video popup, share box, back-to-top)
		$hide = '<style id="dhb-lean-hide">.modal,.modal-backdrop,.wcf--popup-video-wrapper,.aae-popup-content-container,.social_share_wrapper,a.backtop,#trp-floater-ls,.trp-language-switcher-container{display:none!important}</style>';
		$out = preg_replace( '#</head>#i', $hide . '</head>', $out, 1 ) ?? $out;
		$out = preg_replace( '#<script[^>]*>\s*var dFlipLocation.*?</script>#is', '', $out ) ?? $out;
		return $out;
	} );
}, 1 );

// Our pages: start the web font downloads from <head> (Tajawal on Arabic URLs, Poppins on English ones) so headlines do not
// rewrap when the font swaps in (layout shift 0.23 on /ar/, 0.14 on /contact/, 14 Dec 2026). Google Fonts Tajawal v12 / Poppins v24;
// re-check the file names if Google bumps the version.
add_action( 'wp_head', function () {
	if ( ! dhb_is_lean_page() ) { return; }
	$path = isset( $_SERVER['REQUEST_URI'] ) ? (string) $_SERVER['REQUEST_URI'] : '';
	$ar = ( 0 === strpos( $path, '/ar/' ) || false !== strpos( $path, 'lang=ar' ) );
	// Google serves different file names to phones and to desktop browsers: pick the set by user agent (cache safe, runs in the browser).
	echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
	echo "<script>(function(){var m=/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent),"
		. ( $ar
			? "d='tajawal/v12/',f=m?['Iura6YBj_oCad4k1nzSBC5xLhLFw4Q','Iurf6YBj_oCad4k1l8KiHrRpiZtK6GwN9w','Iurf6YBj_oCad4k1l4qkHrRpiZtK6GwN9w']"
			. ":['Iura6YBj_oCad4k1nzSBC45I','Iurf6YBj_oCad4k1l8KiHrRpiYlJ','Iurf6YBj_oCad4k1l4qkHrRpiYlJ'];"
			// English pages: Poppins 400 + 600 (latin), so headings do not rewrap when the font swaps in (CLS 0.14 on /contact/)
			: "d='poppins/v24/',f=m?['pxiEyp8kv8JHgFVrJJfecnFHGPc','pxiByp8kv8JHgFVrLEj6Z1xlFd2JQEk']:['pxiEyp8kv8JHgFVrJJfecg','pxiByp8kv8JHgFVrLEj6Z1xlFQ'];" )
		. "f.forEach(function(n){var l=document.createElement('link');l.rel='preload';l.as='font';l.type='font/woff2';l.crossOrigin='anonymous';"
		. "l.href='https://fonts.gstatic.com/s/'+d+n+'.woff2';document.head.appendChild(l)})})()</script>\n";
}, 1 );
