// DHB - Locations strip on /properties/ + Downtown page SEO
// WPCode PHP snippet, location: Run Everywhere.
// 1) /properties/ (estate_property archive): "Choose a location" cards above the listings.
// 2) /downtown-cairo/ (page 6095): EN/AR SEO title + description (Yoast filters) + LodgingBusiness JSON-LD.
// 3) Main menu labels shown in Arabic on /ar/.

if ( ! function_exists( 'dhb_ar_units' ) ) {
	function dhb_ar_units( $n ) {
		if ( 1 === $n ) { return 'وحدة واحدة'; }
		if ( 2 === $n ) { return 'وحدتان'; }
		return $n . ( $n >= 3 && $n <= 10 ? ' وحدات' : ' وحدة' );
	}
}

if ( ! function_exists( 'dhb_is_ar' ) ) {
	function dhb_is_ar() {
		global $TRP_LANGUAGE;
		$l = ! empty( $TRP_LANGUAGE ) ? $TRP_LANGUAGE : get_locale();
		return 0 === strpos( $l, 'ar' );
	}
}

/* ---------- 1) location strip on /properties/ ---------- */
add_action( 'elementor/theme/before_do_archive', function () {
	if ( ! is_post_type_archive( 'estate_property' ) ) { return; }
	$ar    = dhb_is_ar();
	$cards = array(
		array( $ar ? 'وسط البلد · معروف' : 'Downtown Cairo · Marouf', $ar ? '44 وحدة · استوديوهات عادية وفاخرة وشقق بغرفة أو غرفتين · توافر مباشر' : '44 units · studios, luxury studios, 1 & 2 bedrooms · live availability', home_url( '/downtown-cairo/' ), true ),
	);
	$names = array(
		'giza'   => array( 'Giza Pyramids · Hadayek Al-Ahram', 'الأهرامات · حدائق الأهرام' ),
		'boulaq' => array( 'St. Regis Towers · Nile Corniche', 'أبراج سانت ريجيس · كورنيش النيل' ),
		'maadi'  => array( 'Maadi · Nile Corniche', 'المعادي · كورنيش النيل' ),
	);
	$terms = get_terms( array( 'taxonomy' => 'property_area', 'hide_empty' => true ) );
	if ( ! is_wp_error( $terms ) ) {
		foreach ( $terms as $t ) {
			foreach ( $names as $k => $n ) {
				if ( false !== stripos( $t->slug . ' ' . $t->name, $k ) ) {
					$link = get_term_link( $t );
					if ( is_wp_error( $link ) ) { continue; }
					$cards[] = array( $n[ $ar ? 1 : 0 ], $ar ? dhb_ar_units( (int) $t->count ) : $t->count . ( 1 === (int) $t->count ? ' unit' : ' units' ), $link, false );
				}
			}
		}
	}
	echo '<style>.dhb-loc{max-width:1240px;margin:28px auto 8px;padding:0 18px;font-family:Poppins,system-ui,sans-serif}.dhb-loc h2{font-size:13px!important;letter-spacing:.22em;text-transform:uppercase;color:#a85a28!important;margin:0 0 12px!important;font-weight:600!important}'
		. 'body.rtl .dhb-loc,body.rtl .dhb-loc *{font-family:"El Messiri",Tajawal,sans-serif!important;letter-spacing:0!important}'
		. '.dhb-loc .g{display:grid;grid-template-columns:2fr repeat(3,1fr);gap:12px}@media(max-width:900px){.dhb-loc .g{grid-template-columns:1fr 1fr}.dhb-loc .g a.main{grid-column:1/-1}}'
		. '.dhb-loc a{display:flex;flex-direction:column;justify-content:space-between;gap:10px;min-height:118px;padding:18px 20px;border-radius:18px;background:#FBF8F3;border:1px solid #e6dccf;color:#232220!important;text-decoration:none!important;transition:transform .35s,border-color .35s,box-shadow .35s}'
		. '.dhb-loc a:hover{transform:translateY(-3px);border-color:#DA7535;box-shadow:0 14px 30px rgba(35,34,32,.08)}'
		. '.dhb-loc a.main{background:#14110F;color:#F6EFE6!important;border-color:#14110F}.dhb-loc a b{font-size:19px;font-weight:500;line-height:1.2}.dhb-loc a.main b{font-size:24px}'
		. '.dhb-loc a span{font-size:13px;color:#7b746b}.dhb-loc a.main span{color:rgba(246,239,230,.7)}.dhb-loc a i{font-style:normal;font-size:12.5px;font-weight:600;color:#DA7535}</style>';
	echo '<section class="dhb-loc" aria-label="' . esc_attr( $ar ? 'المواقع' : 'Locations' ) . '"><h2>' . esc_html( $ar ? 'اختر الموقع' : 'Choose a location' ) . '</h2><div class="g">';
	foreach ( $cards as $c ) {
		echo '<a class="' . ( $c[3] ? 'main' : '' ) . '" href="' . esc_url( $c[2] ) . '"><b>' . esc_html( $c[0] ) . '</b><span>' . esc_html( $c[1] ) . '</span><i>' . esc_html( $ar ? 'عرض الوحدات ←' : 'View →' ) . '</i></a>';
	}
	echo '</div></section>';
} );

/* ---------- 2) Downtown page SEO ---------- */
if ( ! function_exists( 'dhb_dt_page' ) ) {
	function dhb_dt_page() { return is_page( 6095 ); }
}
$dhb_dt_title = function ( $t ) { return dhb_dt_page() ? ( dhb_is_ar() ? 'شقق فندقية في وسط البلد، القاهرة | DHB Stays' : 'Downtown Cairo Serviced Apartments – Live Availability | DHB Stays' ) : $t; };
$dhb_dt_desc  = function ( $d ) { return dhb_dt_page() ? ( dhb_is_ar()
	? 'استوديوهات عادية وفاخرة وشقق بغرفة نوم أو غرفتين في وسط البلد (معروف)، على بُعد دقائق سيرًا من المتحف المصري وميدان التحرير. اطّلع على التوافر المباشر واحجز عبر واتساب.'
	: 'Serviced studios, luxury studios and 1–2 bedroom apartments in Downtown Cairo (Marouf), a short walk from the Egyptian Museum and Tahrir. See live availability and book on WhatsApp.' ) : $d; };
add_filter( 'wpseo_title', $dhb_dt_title, 99 );
add_filter( 'wpseo_opengraph_title', $dhb_dt_title, 99 );
add_filter( 'pre_get_document_title', function ( $t ) { return dhb_dt_page() ? ( dhb_is_ar() ? 'شقق فندقية في وسط البلد، القاهرة | DHB Stays' : 'Downtown Cairo Serviced Apartments – Live Availability | DHB Stays' ) : $t; }, 99 );
add_filter( 'wpseo_metadesc', $dhb_dt_desc, 99 );
add_filter( 'wpseo_opengraph_desc', $dhb_dt_desc, 99 );

add_action( 'wp_head', function () {
	if ( ! dhb_dt_page() ) { return; }
	$ld = array(
		'@context'  => 'https://schema.org',
		'@type'     => 'LodgingBusiness',
		'name'      => 'DHB Stays – Downtown Cairo',
		'url'       => home_url( '/downtown-cairo/' ),
		'telephone' => '+201202984444',
		'email'     => 'dhbstayss@outlook.com',
		'address'   => array( '@type' => 'PostalAddress', 'streetAddress' => '43 Abd El-Hameed Saeed St, Marouf', 'addressLocality' => 'Cairo', 'addressRegion' => 'Cairo Governorate', 'postalCode' => '4272137', 'addressCountry' => 'EG' ),
		'geo'       => array( '@type' => 'GeoCoordinates', 'latitude' => 30.0516531, 'longitude' => 31.2370675 ),
		'hasMap'    => 'https://maps.google.com/?cid=10664285056057371215',
		'sameAs'    => array( 'https://www.booking.com/hotel/eg/dhb-stays-downtown-executive-suites.en-gb.html', 'https://www.airbnb.com/users/profile/1665189531628167389', 'https://www.instagram.com/dhb_stays/', 'https://www.facebook.com/profile.php?id=61579918651945' ),
	);
	echo '<script type="application/ld+json">' . wp_json_encode( $ld, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . '</script>' . "\n";
}, 20 );

/* ---------- 2b) New home (page 6134) SEO ---------- */
if ( ! function_exists( 'dhb_home_page' ) ) {
	function dhb_home_page() { return is_page( 6134 ) || ( is_front_page() && 6134 === (int) get_option( 'page_on_front' ) ); }
}
$dhb_home_title = function ( $t ) { return dhb_home_page() ? ( dhb_is_ar() ? 'DHB Stays | شقق فندقية في القاهرة: وسط البلد والنيل والأهرامات' : 'Serviced Apartments in Cairo: Downtown & Nile | DHB Stays' ) : $t; };
$dhb_home_desc  = function ( $d ) { return dhb_home_page() ? ( dhb_is_ar()
	? 'استوديوهات وشقق فندقية مفروشة في وسط البلد، وعلى كورنيش النيل في أبراج سانت ريجيس، وبجوار الأهرامات، وفي المعادي، مع فريق استقبال على مدار الساعة. احجز مباشرة عبر واتساب.'
	: 'Serviced apartments in Cairo with 24/7 reception: studios and apartments in Downtown, on the Nile at St. Regis, by the Pyramids and in Maadi. Book direct.' ) : $d; };
add_filter( 'wpseo_title', $dhb_home_title, 99 );
add_filter( 'wpseo_opengraph_title', $dhb_home_title, 99 );
add_filter( 'pre_get_document_title', $dhb_home_title, 99 );
add_filter( 'wpseo_metadesc', $dhb_home_desc, 99 );
add_filter( 'wpseo_opengraph_desc', $dhb_home_desc, 99 );
$dhb_home_url = function ( $u ) { return dhb_home_page() ? home_url( '/' ) : $u; };
add_filter( 'wpseo_canonical', $dhb_home_url, 99 );
add_filter( 'wpseo_opengraph_url', $dhb_home_url, 99 );
add_action( 'template_redirect', function () {
	$path = trim( (string) wp_parse_url( isset( $_SERVER['REQUEST_URI'] ) ? $_SERVER['REQUEST_URI'] : '', PHP_URL_PATH ), '/' );
	if ( is_page( 6134 ) && preg_match( '#(^|/)dhb-home$#', $path ) ) { wp_safe_redirect( home_url( '/' ), 301 ); exit; }
	// retired URLs (approved cleanup 27 Nov 2026)
	$old = array( 'downtown-cairo-apartments' => '/downtown-cairo/', 'property-list' => '/properties/' );
	$bare = preg_replace( '#^ar/#', '', $path );
	if ( isset( $old[ $bare ] ) ) { wp_safe_redirect( home_url( $old[ $bare ] ), 301 ); exit; }
	// old home (page 3980) is kept as a backup: visitors go to the new home, editors can still open it
	if ( is_page( 3980 ) && ! current_user_can( 'edit_pages' ) ) { wp_safe_redirect( home_url( '/' ), 301 ); exit; }
} );

/* ---------- 2c) Arabic SEO for About (4810) and Contact (3794) — English stays on Yoast ---------- */
if ( ! function_exists( 'dhb_ar_seo' ) ) {
	function dhb_ar_seo() {
		if ( ! dhb_is_ar() ) { return null; }
		if ( is_page( 4810 ) ) { return array( 'من نحن | DHB Stays شقق فندقية في القاهرة', 'تعرّف على DHB Stays: شقق فندقية في وسط البلد وعلى كورنيش النيل وبجوار الأهرامات وفي المعادي، بخدمة فندقية وفريق استقبال على مدار الساعة.' ); }
		if ( is_page( 3794 ) ) { return array( 'تواصل معنا | DHB Stays', 'تواصل مع DHB Stays عبر واتساب أو الهاتف أو البريد الإلكتروني. العنوان: 43 شارع عبد الحميد سعيد، معروف، وسط البلد، القاهرة.' ); }
		return null;
	}
}
$dhb_ar_t = function ( $t ) { $x = dhb_ar_seo(); return $x ? $x[0] : $t; };
$dhb_ar_d = function ( $d ) { $x = dhb_ar_seo(); return $x ? $x[1] : $d; };
add_filter( 'wpseo_title', $dhb_ar_t, 99 );
add_filter( 'wpseo_opengraph_title', $dhb_ar_t, 99 );
add_filter( 'pre_get_document_title', $dhb_ar_t, 99 );
add_filter( 'wpseo_metadesc', $dhb_ar_d, 99 );
add_filter( 'wpseo_opengraph_desc', $dhb_ar_d, 99 );

/* ---------- 3) Arabic main menu labels ---------- */
add_filter( 'wp_nav_menu_objects', function ( $items ) {
	if ( ! dhb_is_ar() ) { return $items; }
	$map = array(
		'home'                              => 'الرئيسية',
		'locations'                         => 'المواقع',
		'properties'                        => 'المواقع',
		'downtown cairo'                    => 'وسط البلد',
		'st. regis towers · nile corniche'  => 'أبراج سانت ريجيس · كورنيش النيل',
		'pyramids view villa · giza'        => 'فيلا بإطلالة على الأهرامات · الجيزة',
		'hilton maadi · nile corniche'      => 'هيلتون المعادي · كورنيش النيل',
		'all properties'                    => 'كل الوحدات',
		'availability'                      => 'المتاح الآن',
		'services'                          => 'الخدمات',
		'restaurant & bar menu'             => 'منيو المطعم والبار',
		'about'                             => 'من نحن',
		'blog'                              => 'المدونة',
		'contact'                           => 'تواصل معنا',
	);
	foreach ( $items as $it ) {
		$k = strtolower( trim( html_entity_decode( wp_strip_all_tags( (string) $it->title ), ENT_QUOTES, 'UTF-8' ) ) );
		if ( isset( $map[ $k ] ) ) { $it->title = $map[ $k ]; }
	}
	return $items;
} );

/* ---------- 4) header menu: keep the top items on one line (Locations has a dropdown) ---------- */
add_action( 'wp_head', function () {
	if ( dhb_is_ar() ) { echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=El+Messiri:wght@400;500;600&amp;display=swap">'; }
	echo '<style>[data-elementor-type=header] .elementor-nav-menu--main>ul.elementor-nav-menu{flex-wrap:nowrap!important}[data-elementor-type=header] .elementor-nav-menu--main>ul.elementor-nav-menu>li>a.elementor-item{padding-left:10px!important;padding-right:10px!important;white-space:nowrap}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu{min-width:300px!important;margin-top:16px!important;padding:8px!important;border-radius:18px!important;background:#FBF8F3!important;border:1px solid #e6dccf!important;box-shadow:0 20px 44px rgba(35,34,32,.14)!important}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu::after{content:"";position:absolute;left:0;right:0;top:-18px;height:18px}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu a.elementor-sub-item{padding:11px 14px!important;border-radius:11px!important;font-size:15px!important;line-height:1.35!important;color:#232220!important;background:transparent!important;border:0!important}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu a.elementor-sub-item:hover,[data-elementor-type=header] .elementor-nav-menu--main .sub-menu a.elementor-sub-item.highlighted{background:#F3EEE6!important;color:#DA7535!important}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu li:last-child{margin-top:4px;padding-top:4px;border-top:1px solid #e6dccf}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu li:last-child a.elementor-sub-item{color:#DA7535!important;font-weight:600!important;font-size:14px!important}[data-elementor-type=header] .elementor-nav-menu--main .sub-menu a.elementor-sub-item{white-space:nowrap}.elementor-4900 .elementor-element-5ca3018,.elementor-4900 .elementor-element-64f05c6{width:auto!important;max-width:none!important;flex:0 0 auto!important}.elementor-4900 .elementor-element-64f05c6{padding-left:18px!important;padding-right:18px!important}body.rtl [data-elementor-type=header] .elementor-nav-menu a,body.rtl [data-elementor-type=header] .elementor-nav-menu--dropdown a{font-family:"El Messiri",Tajawal,"Segoe UI",Tahoma,sans-serif!important;letter-spacing:0!important}@media (max-width:1300px){[data-elementor-type=header] .elementor-nav-menu--main>ul.elementor-nav-menu>li>a.elementor-item{padding-left:7px!important;padding-right:7px!important;font-size:14px!important}}</style>';
}, 99 );

/* ---------- 5) narrow-screen side menu (header 4900, icon-list 312c49f): same structure as the main menu, EN/AR ---------- */
add_action( 'wp_footer', function () {
	$ar    = dhb_is_ar();
	$items = array(
		array( 'm', '/', 'Home', 'الرئيسية' ),
		array( 'l', '', 'Locations', 'المواقع' ),
		array( 's', '/downtown-cairo/', 'Downtown Cairo', 'وسط البلد' ),
		array( 's', '/area/nile-corniche-boulaq/', 'St. Regis Towers', 'أبراج سانت ريجيس' ),
		array( 's', '/properties/dhb-stays-3br-pyramids-view-villa-at-hadayek-al-ahram/', 'Pyramids View Villa', 'فيلا الأهرامات' ),
		array( 's', '/properties/hilton-maadi-urban-apartment/', 'Hilton Maadi', 'هيلتون المعادي' ),
		array( 'm', '/availability/', 'Availability', 'المتاح الآن' ),
		array( 'm', '/dhb-services/', 'Services', 'الخدمات' ),
		array( 'm', '/menu/', 'Restaurant & Bar Menu', 'منيو المطعم والبار' ),
		array( 'm', '/about/', 'About', 'من نحن' ),
		array( 'm', '/contact/', 'Contact', 'تواصل معنا' ),
	);
	$out = array();
	foreach ( $items as $it ) { $out[] = array( $it[0], $it[1] ? home_url( $it[1] ) : '', $ar ? $it[3] : $it[2] ); }
	echo '<script>(function(){var I=' . wp_json_encode( $out, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) . ';'
		. 'function esc(t){var d=document.createElement("div");d.textContent=t;return d.innerHTML}'
		. 'document.querySelectorAll(".elementor-element-312c49f ul.elementor-icon-list-items").forEach(function(ul){'
		. 'var ic=ul.querySelector(".elementor-icon-list-icon");ic=ic?ic.outerHTML:"";var h="";'
		. 'I.forEach(function(x){if(x[0]==="l"){h+="<li class=\"elementor-icon-list-item dhb-label\"><span class=\"elementor-icon-list-text\">"+esc(x[2])+"</span></li>";return}'
		. 'h+="<li class=\"elementor-icon-list-item"+(x[0]==="s"?" dhb-sub":"")+"\"><a href=\""+x[1]+"\">"+(x[0]==="s"?"":ic)+"<span class=\"elementor-icon-list-text\">"+esc(x[2])+"</span></a></li>"});'
		. 'ul.innerHTML=h;ul.classList.add("dhb-side")});'
		. '})();</script>';
}, 99 );
add_action( 'wp_head', function () {
	$w = '.elementor-element-312c49f';
	echo '<style>body.rtl .elementor-4900 .elementor-element.elementor-element-21ca9e5{--padding-right:28px;--padding-left:0px;padding-right:28px!important;padding-left:0!important}.elementor-element-bf3cd6f{max-height:calc(100svh - 24px);overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain}.elementor-element-bf3cd6f .elementor-element-57713f0{display:none!important}'
		. $w . ' .dhb-side .elementor-icon-list-text{font-size:30px!important;line-height:1.15!important}'
		. $w . ' .dhb-side li.dhb-label{padding-top:10px!important}'
		. $w . ' .dhb-side li.dhb-label .elementor-icon-list-text{font-size:13px!important;letter-spacing:.24em;text-transform:uppercase;opacity:.75;color:#fff!important}'
		. $w . ' .dhb-side li.dhb-sub a{padding-inline-start:18px;border-inline-start:2px solid rgba(255,255,255,.45)}'
		. $w . ' .dhb-side li.dhb-sub .elementor-icon-list-text{font-size:21px!important;opacity:.95}'
		. 'body.rtl ' . $w . ' .dhb-side li.dhb-label .elementor-icon-list-text{letter-spacing:0;font-size:15px!important}'
		. 'body.rtl ' . $w . ' .dhb-side .elementor-icon-list-icon svg{transform:scaleX(-1)}'
		. 'body.rtl ' . $w . ' .dhb-side .elementor-icon-list-text{font-family:"El Messiri",Tajawal,"Segoe UI",sans-serif!important}</style>';
}, 99 );

/* ---------- 6) SEO hygiene (28 Nov 2026) ---------- */
// 6a) one host only: www.dhbstays.net -> dhbstays.net (it served a full duplicate copy with 200)
add_action( 'init', function () {
	$h = isset( $_SERVER['HTTP_HOST'] ) ? strtolower( $_SERVER['HTTP_HOST'] ) : '';
	if ( 'www.dhbstays.net' !== $h ) { return; }
	$m = isset( $_SERVER['REQUEST_METHOD'] ) ? $_SERVER['REQUEST_METHOD'] : 'GET';
	$u = isset( $_SERVER['REQUEST_URI'] ) ? $_SERVER['REQUEST_URI'] : '/';
	if ( ( 'GET' !== $m && 'HEAD' !== $m ) || preg_match( '#^/(wp-admin|wp-login|wp-json|wp-cron|xmlrpc)#', $u ) ) { return; }
	wp_redirect( 'https://dhbstays.net' . $u, 301, 'DHB' );
	exit;
}, 0 );

// 6b) keep redirected / system / thin URLs out of the sitemap
add_filter( 'wpseo_exclude_from_sitemap_by_post_ids', function ( $ids ) {
	return array_merge( (array) $ids, array( 3980, 5964, 5965, 5966 ) ); // old home (301), cart, checkout, my-account
} );
add_filter( 'wpseo_sitemap_exclude_taxonomy', function ( $x, $tax ) { return 'post_tag' === $tax ? true : $x; }, 10, 2 );
add_filter( 'wpseo_sitemap_exclude_author', '__return_empty_array' );
add_filter( 'wpseo_robots', function ( $r ) { return is_tag() ? 'noindex, follow' : $r; }, 99 );

// 6c) one-time data fix: Services page 5454 was set to noindex,nofollow; old home 3980 was indexable
add_action( 'admin_init', function () {
	if ( get_option( 'dhb_seo_fix_1' ) ) { return; }
	update_option( 'dhb_seo_fix_1', gmdate( 'c' ), false );
	delete_post_meta( 5454, '_yoast_wpseo_meta-robots-noindex' );
	delete_post_meta( 5454, '_yoast_wpseo_meta-robots-nofollow' );
	update_post_meta( 3980, '_yoast_wpseo_meta-robots-noindex', '1' );
	if ( function_exists( 'YoastSEO' ) ) {
		try {
			$w = YoastSEO()->classes->get( '\Yoast\WP\SEO\Integrations\Watchers\Indexable_Post_Watcher' );
			foreach ( array( 5454, 3980 ) as $id ) { $w->build_indexable( $id ); }
		} catch ( \Throwable $e ) { update_option( 'dhb_seo_fix_1_err', $e->getMessage(), false ); }
	}
} );

// 6d) titles + descriptions for Services (5454) and Restaurant & Bar Menu (6065), EN/AR
if ( ! function_exists( 'dhb_page_seo' ) ) {
	function dhb_page_seo( $i ) {
		$m = array(
			5454 => array(
				array( 'Guest Services: Dining, Laundry & Airport Transfers | DHB Stays', 'Guest services at DHB Stays in Downtown Cairo: restaurant and bar, rooftop, laundry with set prices, airport transfers and private cars, and a 24/7 reception team.' ),
				array( 'خدمات الضيوف: المطعم والمغسلة والتوصيل من المطار | DHB Stays', 'خدمات الضيوف في DHB Stays بوسط القاهرة: مطعم وبار، وسطح، ومغسلة بأسعار محددة، وتوصيل من المطار وإليه، وسيارات خاصة، وفريق استقبال على مدار الساعة.' ),
			),
			6065 => array(
				array( 'Restaurant & Bar Menu | DHB Stays Downtown Cairo', 'The DHB Stays restaurant and bar menu in Downtown Cairo: food, coffee and drinks for our guests, with current prices.' ),
				array( 'منيو المطعم والبار | DHB Stays وسط القاهرة', 'منيو المطعم والبار في DHB Stays بوسط القاهرة: الأطعمة والقهوة والمشروبات المتاحة لضيوفنا، بالأسعار الحالية.' ),
			),
			6176 => array(
				array( 'Studio Apartments in Downtown Cairo | Serviced Studios | DHB Stays', 'Serviced studio apartments in Downtown Cairo for one or two guests, a short walk from Tahrir Square and the Egyptian Museum, with 24/7 reception and self check-in. Book direct.' ),
				array( 'استوديوهات فندقية مفروشة في وسط البلد بالقاهرة | DHB Stays', 'استوديوهات فندقية مفروشة في وسط البلد لضيف أو ضيفين، على بُعد خطوات من ميدان التحرير والمتحف المصري، مع استقبال على مدار الساعة ودخول ذاتي. احجز مباشرة.' ),
			),
			6177 => array(
				array( 'Luxury Studios in Downtown Cairo | New Serviced Studios | DHB Stays', 'Eleven new luxury studios in Downtown Cairo for two guests: walnut panelling, smart TV, work desk and walk-in rain shower, with 24/7 reception. Book direct with DHB Stays.' ),
				array( 'استوديوهات فاخرة في وسط البلد بالقاهرة | DHB Stays', 'أحد عشر استوديو فاخرًا جديدًا في وسط البلد لضيفين: تجليد من خشب الجوز وتلفاز ذكي ومكتب للعمل ودُش مطري، مع استقبال على مدار الساعة. احجز مباشرة مع DHB Stays.' ),
			),
			6178 => array(
				array( 'One-Bedroom Apartments in Downtown Cairo | DHB Stays', 'One-bedroom apartments in Downtown Cairo for up to three guests, with a separate living room, kitchen and 24/7 reception. Daily or monthly stays.' ),
				array( 'شقق فندقية بغرفة نوم في وسط البلد بالقاهرة | DHB Stays', 'شقق فندقية مفروشة بغرفة نوم في وسط البلد تتسع حتى 3 ضيوف، بصالة معيشة منفصلة ومطبخ واستقبال على مدار الساعة ودخول ذاتي. إقامة يومية أو شهرية، احجز مباشرة.' ),
			),
			6179 => array(
				array( 'Two-Bedroom Apartments in Downtown Cairo | DHB Stays', 'Two-bedroom apartments in Downtown Cairo for families and groups of up to four, with a living room, kitchen and 24/7 reception. Daily or monthly stays.' ),
				array( 'شقق فندقية بغرفتي نوم في وسط البلد للعائلات | DHB Stays', 'شقق فندقية مفروشة بغرفتي نوم في وسط البلد للعائلات والمجموعات الصغيرة حتى 4 ضيوف، بصالة معيشة ومطبخ واستقبال على مدار الساعة. إقامة يومية أو شهرية، احجز مباشرة.' ),
			),
			6252 => array(
				array( 'Live Availability: Serviced Apartments in Downtown Cairo | DHB Stays', 'See which studios, luxury studios and 1–2 bedroom apartments are free in Downtown Cairo for your dates, live from our booking system. Reception confirms on WhatsApp.' ),
				array( 'الوحدات المتاحة الآن: شقق فندقية في وسط البلد بالقاهرة | DHB Stays', 'اعرف الاستوديوهات العادية والفاخرة والشقق بغرفة أو غرفتين المتاحة في وسط البلد لتواريخك، مباشرة من نظام الحجز لدينا، ويؤكد لك الاستقبال عبر واتساب.' ),
			),
			6182 => array(
				array( 'Cairo Airport to Downtown Cairo: Uber, Taxi, Bus or Private Transfer | DHB Stays', 'How to get from Cairo International Airport to Downtown Cairo: private transfer, Uber or Careem, taxi or bus, travel times and tips for landing before check-in.' ),
				array( 'من مطار القاهرة إلى وسط البلد: أوبر أو تاكسي أو توصيل خاص | DHB Stays', 'كيف تصل من مطار القاهرة الدولي إلى وسط البلد: التوصيل الخاص، وأوبر وكريم، والتاكسي والحافلات، مع مدة الرحلة ونصائح إذا وصلت قبل موعد تسجيل الوصول.' ),
			),
			6183 => array(
				array( 'How to Visit the Grand Egyptian Museum from Downtown Cairo | DHB Stays', 'Getting from Downtown Cairo to the Grand Egyptian Museum by car, Uber or metro, booking tickets online, how long to stay and adding the Pyramids on the same day.' ),
				array( 'زيارة المتحف المصري الكبير من وسط القاهرة: طرق الوصول ونصائح | DHB Stays', 'كيف تصل من وسط القاهرة إلى المتحف المصري الكبير بالسيارة أو أوبر أو المترو، وحجز التذاكر عبر الإنترنت، ومدة الزيارة، وإضافة الأهرامات في اليوم نفسه.' ),
			),
		);
		$id = (int) get_queried_object_id();
		if ( ! is_singular() || ! isset( $m[ $id ] ) ) { return null; }
		return $m[ $id ][ dhb_is_ar() ? 1 : 0 ][ $i ];
	}
}
foreach ( array( 'wpseo_title', 'wpseo_opengraph_title', 'pre_get_document_title' ) as $f ) {
	add_filter( $f, function ( $t ) { $v = dhb_page_seo( 0 ); return null === $v ? $t : $v; }, 99 );
}
foreach ( array( 'wpseo_metadesc', 'wpseo_opengraph_desc' ) as $f ) {
	add_filter( $f, function ( $d ) { $v = dhb_page_seo( 1 ); return null === $v ? $d : $v; }, 99 );
}

/* ---------- 7) server-side copy per language (28 Nov 2026) ----------
   The page builders (Website/_ssr.py) pre-fill headings/text as [dhb_en]…[/dhb_en][dhb_ar]…[/dhb_ar]
   so crawlers that do not run JS still read the page; only the language of the URL is printed. */
add_shortcode( 'dhb_en', function ( $a, $c = '' ) { return dhb_is_ar() ? '' : do_shortcode( (string) $c ); } );
add_shortcode( 'dhb_ar', function ( $a, $c = '' ) { return dhb_is_ar() ? do_shortcode( (string) $c ) : ''; } );

/* ---------- 8) Arabic titles for the bilingual blog posts (28 Nov 2026) ----------
   Post content holds [dhb_en]/[dhb_ar]; the theme prints the post title as H1, so give it the Arabic title on /ar/. */
if ( ! function_exists( 'dhb_post_ar_title' ) ) {
	function dhb_post_ar_title( $id ) {
		$m = array(
			6182 => 'من مطار القاهرة إلى وسط البلد: كيف تصل إلى فندقك',
			6183 => 'كيف تزور المتحف المصري الكبير من وسط القاهرة',
		);
		return isset( $m[ $id ] ) ? $m[ $id ] : null;
	}
}
add_filter( 'the_title', function ( $t, $id = 0 ) {
	if ( is_admin() || ! $id || ! dhb_is_ar() ) { return $t; }
	$a = dhb_post_ar_title( (int) $id );
	return null === $a ? $t : $a;
}, 20, 2 );
