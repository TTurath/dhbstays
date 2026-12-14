// DHB - Properties page: public listings endpoint + new /properties/ page
// WPCode PHP snippet, location: Run Everywhere.
// 1) GET /wp-json/dhb/v1/listings — public card data for every published estate_property (no guest data, cached 10 min).
// 2) /properties/ (first page, no query string) renders the content of the private page set in option `dhb_props_page`.
//    Rollback: delete the option or deactivate this snippet → the old WP Rentals archive comes back.

add_action( 'rest_api_init', function () {
	register_rest_route( 'dhb/v1', '/listings', array(
		'methods'             => 'GET',
		'permission_callback' => '__return_true',
		'callback'            => function ( $req ) {
			if ( $req->get_param( 'debug' ) && current_user_can( 'edit_posts' ) ) {
				$p = get_posts( array( 'post_type' => 'estate_property', 'numberposts' => 1, 'post_status' => 'publish' ) );
				$m = $p ? get_post_meta( $p[0]->ID ) : array();
				$keys = array();
				foreach ( $m as $k => $v ) { if ( '_' !== $k[0] ) { $keys[ $k ] = is_array( $v ) ? substr( (string) $v[0], 0, 60 ) : ''; } }
				return array( 'keys' => $keys, 'tax' => get_object_taxonomies( 'estate_property' ) );
			}
			$cached = get_transient( 'dhb_listings_v1' );
			if ( false !== $cached && ! $req->get_param( 'fresh' ) ) { return $cached; }
			$out = array();
			$ps  = get_posts( array( 'post_type' => 'estate_property', 'numberposts' => 200, 'post_status' => 'publish', 'orderby' => 'menu_order date', 'order' => 'ASC' ) );
			$terms = function ( $id, $tax ) {
				$t = get_the_terms( $id, $tax );
				return ( $t && ! is_wp_error( $t ) ) ? array_values( array_map( function ( $x ) { return $x->slug; }, $t ) ) : array();
			};
			foreach ( $ps as $p ) {
				$title = html_entity_decode( get_the_title( $p ), ENT_QUOTES, 'UTF-8' );
				$code  = preg_match( '/\b([BG])\s*-?\s*(\d{3})\b/i', $title . ' ' . $p->post_name, $mm ) ? strtoupper( $mm[1] ) . '-' . $mm[2] : '';
				$img   = get_the_post_thumbnail_url( $p, 'medium_large' );
				$out[] = array(
					'id'    => $p->ID,
					'link'  => get_permalink( $p ),
					'title' => $title,
					'code'  => $code,
					'img'   => $img ? $img : '',
					'area'  => $terms( $p->ID, 'property_area' ),
					'city'  => $terms( $p->ID, 'property_city' ),
					'cat'   => $terms( $p->ID, 'property_category' ),
					'act'   => $terms( $p->ID, 'property_action_category' ),
					'guests'=> (int) get_post_meta( $p->ID, 'guest_no', true ),
					'beds'  => (int) get_post_meta( $p->ID, 'property_bedrooms', true ),
					'baths' => (float) get_post_meta( $p->ID, 'property_bathrooms', true ),
				);
			}
			$res = array( 'listings' => $out, 'updated' => gmdate( 'c' ) );
			set_transient( 'dhb_listings_v1', $res, 10 * MINUTE_IN_SECONDS );
			return $res;
		},
	) );
} );
add_action( 'save_post_estate_property', function () { delete_transient( 'dhb_listings_v1' ); } );

/* ---------- 2) /properties/ → new page (private page 6149) ---------- */
if ( ! defined( 'DHB_PROPS_PAGE' ) ) { define( 'DHB_PROPS_PAGE', 6149 ); }
if ( ! function_exists( 'dhb_props_takeover' ) ) {
	function dhb_props_takeover() {
		if ( ! is_post_type_archive( 'estate_property' ) || is_search() ) { return false; }
		// keep the old WP Rentals archive for its own search / filter URLs
		$ok = array( 'loc', 'type', 'g', 'lang', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id', 'gclid', 'fbclid', 'nc',
			'srsltid', 'gad_source', 'gad_campaignid', 'gbraid', 'wbraid', 'msclkid', 'ttclid', 'twclid', 'igshid', '_gl', 'ref' ); // ad / Google click tags (14 Dec 2026)
		foreach ( array_keys( $_GET ) as $k ) { if ( ! in_array( $k, $ok, true ) ) { return false; } }
		$p = get_post( DHB_PROPS_PAGE );
		return ( $p && 'page' === $p->post_type ) ? $p : false;
	}
}
add_action( 'template_redirect', function () {
	$p = dhb_props_takeover();
	if ( ! $p ) { return; }
	if ( is_paged() ) { wp_safe_redirect( get_post_type_archive_link( 'estate_property' ), 301 ); exit; }
	$html = apply_filters( 'the_content', $p->post_content );
	?><!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo( 'charset' ); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1">
<?php wp_head(); ?>
</head>
<body <?php body_class( 'dhb-props elementor-template-canvas' ); ?>>
<?php wp_body_open(); echo $html; wp_footer(); ?>
</body>
</html>
	<?php
	exit;
}, 20 );
// the private source page itself never shows to visitors at its own URL
add_action( 'template_redirect', function () {
	if ( is_page( DHB_PROPS_PAGE ) ) { wp_safe_redirect( get_post_type_archive_link( 'estate_property' ), 301 ); exit; }
}, 5 );
/* SEO for /properties/ (EN + AR) */
if ( ! function_exists( 'dhb_props_seo' ) ) {
	function dhb_props_seo() {
		if ( ! is_post_type_archive( 'estate_property' ) || ! dhb_props_takeover() ) { return null; }
		$ar = function_exists( 'dhb_is_ar' ) && dhb_is_ar();
		return $ar
			? array( 'كل الوحدات | شقق فندقية واستوديوهات في القاهرة | DHB Stays', 'استوديوهات وشقق فندقية في وسط البلد، وأجنحة مطلة على النيل في أبراج سانت ريجيس، وفيلا بجوار الأهرامات، وشقة في هيلتون المعادي. اعرف المتاح الليلة واحجز مباشرة.' )
			: array( 'Serviced Apartments & Studios in Cairo | DHB Stays', 'Serviced apartments and studios in Cairo: Downtown, Nile view suites at St. Regis, a Pyramids view villa and Hilton Maadi. Book direct with DHB Stays.' );
	}
}
$dhb_pt = function ( $t ) { $x = dhb_props_seo(); return $x ? $x[0] : $t; };
$dhb_pd = function ( $d ) { $x = dhb_props_seo(); return $x ? $x[1] : $d; };
add_filter( 'wpseo_title', $dhb_pt, 99 );
add_filter( 'wpseo_opengraph_title', $dhb_pt, 99 );
add_filter( 'pre_get_document_title', $dhb_pt, 99 );
add_filter( 'wpseo_metadesc', $dhb_pd, 99 );
add_filter( 'wpseo_opengraph_desc', $dhb_pd, 99 );

/* ---------- 3) single unit pages → new template (private page DHB_UNIT_PAGE) with the listing's public data ---------- */
if ( ! defined( 'DHB_UNIT_PAGE' ) ) { define( 'DHB_UNIT_PAGE', 6158 ); } // template page id; 0 = old WP Rentals unit pages
if ( ! function_exists( 'dhb_unit_data' ) ) {
	function dhb_unit_data( $p ) {
		$id   = $p->ID;
		$m    = function ( $k ) use ( $id ) { $v = get_post_meta( $id, $k, true ); return is_string( $v ) ? trim( $v ) : $v; };
		$tn   = function ( $tax ) use ( $id ) { $t = get_the_terms( $id, $tax ); return ( $t && ! is_wp_error( $t ) ) ? array_values( array_map( function ( $x ) { return $x->slug; }, $t ) ) : array(); };
		$title = html_entity_decode( get_the_title( $p ), ENT_QUOTES, 'UTF-8' );
		$code  = preg_match( '/\b([BG])\s*-?\s*(\d{3})\b/i', $title . ' ' . $p->post_name, $mm ) ? strtoupper( $mm[1] ) . '-' . $mm[2] : '';
		// gallery: featured first, then the WP Rentals gallery / attached images
		$ids = array();
		$f   = get_post_thumbnail_id( $id );
		if ( $f ) { $ids[] = (int) $f; }
		foreach ( array( 'wpestate_property_gallery', 'image_to_attach' ) as $k ) {
			$v = $m( $k );
			if ( is_array( $v ) ) { $v = implode( ',', $v ); }
			foreach ( preg_split( '/[,\s]+/', (string) $v ) as $x ) { if ( (int) $x ) { $ids[] = (int) $x; } }
		}
		if ( count( $ids ) < 2 ) {
			foreach ( get_children( array( 'post_parent' => $id, 'post_type' => 'attachment', 'post_mime_type' => 'image', 'orderby' => 'menu_order', 'order' => 'ASC', 'numberposts' => 40 ) ) as $a ) { $ids[] = $a->ID; }
		}
		$gal = array();
		foreach ( array_unique( $ids ) as $aid ) {
			$l = wp_get_attachment_image_src( $aid, 'large' );
			$s = wp_get_attachment_image_src( $aid, 'medium_large' );
			if ( $l ) { $gal[] = array( $l[0], $s ? $s[0] : $l[0], (int) $l[1], (int) $l[2] ); }
			if ( count( $gal ) >= 30 ) { break; }
		}
		// amenities: flat unique list (the parent groups in this taxonomy are unreliable)
		$feat = array();
		$ft   = get_the_terms( $id, 'property_features' );
		if ( $ft && ! is_wp_error( $ft ) ) {
			$parents = array();
			foreach ( $ft as $t ) { if ( $t->parent ) { $parents[ $t->parent ] = true; } }
			foreach ( $ft as $t ) { if ( ! isset( $parents[ $t->term_id ] ) ) { $feat[] = html_entity_decode( $t->name, ENT_QUOTES, 'UTF-8' ); } }
			$feat = array_values( array_unique( $feat ) );
		}
		$desc = wp_kses( wpautop( strip_shortcodes( $p->post_content ) ), array( 'p' => array(), 'br' => array(), 'strong' => array(), 'b' => array(), 'em' => array(), 'ul' => array(), 'ol' => array(), 'li' => array(), 'h3' => array(), 'h4' => array() ) );
		return array(
			'id' => $id, 'link' => get_permalink( $p ), 'title' => $title, 'code' => $code,
			'area' => $tn( 'property_area' ), 'cat' => $tn( 'property_category' ), 'act' => $tn( 'property_action_category' ),
			'guests' => (int) $m( 'guest_no' ), 'beds' => (int) $m( 'property_bedrooms' ), 'bedsLabel' => (string) $m( 'property_bedrooms' ),
			'baths' => (float) $m( 'property_bathrooms' ), 'size' => (string) $m( 'property_size' ),
			'checkin' => (string) $m( 'check-in-hour' ), 'checkout' => (string) $m( 'check-out-hour' ),
			'rules' => array( 'smoking' => (string) $m( 'smoking_allowed' ), 'party' => (string) $m( 'party_allowed' ), 'pets' => (string) $m( 'pets_allowed' ), 'children' => (string) $m( 'children_allowed' ) ),
			'other' => wp_strip_all_tags( (string) $m( 'other_rules' ) ),
			'lat' => (float) $m( 'property_latitude' ), 'lng' => (float) $m( 'property_longitude' ),
			'address' => (string) $m( 'property_address' ),
			'gallery' => $gal, 'features' => $feat, 'desc' => $desc,
		);
	}
}
add_action( 'template_redirect', function () {
	if ( ! DHB_UNIT_PAGE || ! is_singular( 'estate_property' ) ) { return; }
	if ( isset( $_GET['classic'] ) ) { return; } // ?classic=1 shows the old WP Rentals page (for checks)
	$tpl = get_post( DHB_UNIT_PAGE );
	if ( ! $tpl ) { return; }
	$data = dhb_unit_data( get_queried_object() );
	$html = apply_filters( 'the_content', $tpl->post_content );
	// server-side H1 (same words as the SEO title) for crawlers that do not run JS; the page JS re-renders it
	$h1   = preg_replace( '/\s*(\||&#124;)\s*DHB Stays\s*$/u', '', wp_get_document_title() );
	$html = str_replace( '<h1 class="u-h1" id="uH"></h1>', '<h1 class="u-h1" id="uH">' . $h1 . '</h1>', $html );
	?><!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo( 'charset' ); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1">
<?php wp_head(); ?>
</head>
<body <?php body_class( 'dhb-unit elementor-template-canvas' ); ?>>
<?php wp_body_open(); ?>
<script type="application/json" id="dhb-unit-data"><?php echo wp_json_encode( $data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP ); ?></script>
<?php echo $html; wp_footer(); ?>
</body>
</html>
	<?php
	exit;
}, 20 );
add_action( 'template_redirect', function () {
	if ( DHB_UNIT_PAGE && is_page( DHB_UNIT_PAGE ) ) { wp_safe_redirect( get_post_type_archive_link( 'estate_property' ), 301 ); exit; }
}, 5 );
// public preview data for building the template: /wp-json/dhb/v1/unit/<id>
add_action( 'rest_api_init', function () {
	register_rest_route( 'dhb/v1', '/unit/(?P<id>\d+)', array(
		'methods' => 'GET', 'permission_callback' => '__return_true',
		'callback' => function ( $r ) {
			$p = get_post( (int) $r['id'] );
			if ( ! $p || 'estate_property' !== $p->post_type || 'publish' !== $p->post_status ) { return new WP_Error( 'nf', 'not found', array( 'status' => 404 ) ); }
			return dhb_unit_data( $p );
		},
	) );
} );


/* Arabic SEO title/description for unit pages */
if ( ! function_exists( 'dhb_unit_ar_seo' ) ) {
	function dhb_unit_ar_seo() {
		if ( ! DHB_UNIT_PAGE || ! is_singular( 'estate_property' ) || ! function_exists( 'dhb_is_ar' ) || ! dhb_is_ar() ) { return null; }
		$p = get_queried_object();
		$t = get_the_title( $p ) . ' ' . $p->post_name;
		$code = preg_match( '/\b([BG])\s*-?\s*(\d{3})\b/i', $t, $m ) ? strtoupper( $m[1] ) . '-' . $m[2] : '';
		$act  = wp_get_post_terms( $p->ID, 'property_action_category', array( 'fields' => 'slugs' ) );
		$act  = is_wp_error( $act ) ? array() : $act;
		if ( stripos( $t, 'regis' ) !== false ) { $n = ( stripos( $t, '3 bedroom' ) !== false ? 'جناح بثلاث غرف نوم' : 'جناح بغرفة نوم' ) . ' في أبراج سانت ريجيس'; }
		elseif ( stripos( $t, 'pyramid' ) !== false ) { $n = 'فيلا بإطلالة على الأهرامات في حدائق الأهرام'; }
		elseif ( stripos( $t, 'maadi' ) !== false ) { $n = 'شقة بغرفة نوم في هيلتون المعادي'; }
		elseif ( in_array( 'studio', $act, true ) ) { $n = 'استوديو فندقي ' . $code . ' في وسط البلد'; }
		elseif ( in_array( '2-br', $act, true ) ) { $n = 'شقة فندقية بغرفتي نوم ' . $code . ' في وسط البلد'; }
		else { $n = 'شقة فندقية بغرفة نوم ' . $code . ' في وسط البلد'; }
		$n = trim( preg_replace( '/\s+/', ' ', $n ) );
		return array( $n . ' | DHB Stays', $n . '، بخدمة فندقية وفريق استقبال على مدار الساعة. أرسل تواريخك واحجز مباشرة عبر واتساب.' );
	}
}
$dhb_ut = function ( $x ) { $r = dhb_unit_ar_seo(); return $r ? $r[0] : $x; };
$dhb_ud = function ( $x ) { $r = dhb_unit_ar_seo(); return $r ? $r[1] : $x; };
add_filter( 'wpseo_title', $dhb_ut, 99 );
add_filter( 'wpseo_opengraph_title', $dhb_ut, 99 );
add_filter( 'pre_get_document_title', $dhb_ut, 99 );
add_filter( 'wpseo_metadesc', $dhb_ud, 99 );
add_filter( 'wpseo_opengraph_desc', $dhb_ud, 99 );

/* ---------- 4) site footer (Elementor footer location, used on blog / posts / remaining theme pages) → DHB footer, EN/AR ---------- */
add_action( 'elementor/theme/before_do_footer', function () { ob_start(); }, 1 );
add_action( 'elementor/theme/after_do_footer', function () {
	if ( ob_get_level() ) { ob_end_clean(); }
	$ar = function_exists( 'dhb_is_ar' ) && dhb_is_ar();
	$L  = function ( $en, $a ) use ( $ar ) { return esc_html( $ar ? $a : $en ); };
	$u  = function ( $p ) { return esc_url( home_url( $p ) ); };
	$up = 'https://dhbstays.net/wp-content/uploads/2026/01/';
	echo '<style>@font-face{font-family:"PP-Pangaia";src:url("' . $up . 'PPPangaia-Ultralight.woff") format("woff");font-weight:200;font-display:swap}@font-face{font-family:"PP-Pangaia";src:url("' . $up . 'PPPangaia-Medium.woff") format("woff");font-weight:500;font-display:swap}'
		. '.dhbf{background:#14110F;color:#F6EFE6;font-family:Poppins,"Segoe UI",system-ui,sans-serif;font-size:14px;line-height:1.6;position:relative;overflow:hidden}'
		. '.dhbf *{box-sizing:border-box}.dhbf a{color:inherit;text-decoration:none}'
		. 'body.rtl .dhbf,body.rtl .dhbf *{font-family:Tajawal,"El Messiri","Segoe UI",sans-serif!important;letter-spacing:0!important}'
		. 'body.rtl .dhbf .ba{font-family:"PP-Pangaia","Cormorant Garamond",Georgia,serif!important}'
		. '.dhbf .in{max-width:1240px;margin:0 auto;padding:0 max(18px,env(safe-area-inset-left,0px))}'
		. '.dhbf .cta{display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between;padding:34px 0;border-bottom:1px solid rgba(246,239,230,.14)}'
		. '.dhbf .cta h3{margin:0;font-family:"PP-Pangaia","Cormorant Garamond",Georgia,serif;font-weight:400;font-size:clamp(26px,3vw,38px);line-height:1.1;color:#F6EFE6}'
		. 'body.rtl .dhbf .cta h3{font-family:"El Messiri",Tajawal,sans-serif!important;font-weight:500}'
		. '.dhbf .cta h3 em{font-style:normal;color:#E19463}'
		. '.dhbf .btns{display:flex;flex-wrap:wrap;gap:10px}'
		. '.dhbf .pill{display:inline-flex;align-items:center;gap:8px;padding:12px 20px;border-radius:999px;font-weight:500;font-size:14px;transition:transform .35s,background .35s}'
		. '.dhbf .pill:hover{transform:translateY(-2px)}.dhbf .wa{background:#1f9d58;color:#fff}.dhbf .tl{border:1px solid rgba(246,239,230,.35)}.dhbf .tl:hover{background:#fff;color:#232220}'
		. '.dhbf .ba{font-family:"PP-Pangaia","Cormorant Garamond",Georgia,serif;font-weight:200;font-size:clamp(46px,9vw,120px);line-height:.95;letter-spacing:-.02em;margin:40px 0 6px}'
		. '.dhbf .ba em{font-style:normal;color:#E19463;font-weight:500}.dhbf .ba-ar{font-family:"El Messiri",Tajawal,sans-serif;font-size:clamp(20px,2.6vw,30px);color:#E19463}'
		. '.dhbf .cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px;border-top:1px solid rgba(246,239,230,.14);margin-top:28px;padding:26px 0;color:rgba(246,239,230,.72)}'
		. '@media(max-width:760px){.dhbf .cols{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}'
		. '.dhbf .cols b{display:block;color:#F6EFE6;font-weight:500;margin-bottom:8px}.dhbf .cols a{display:block;color:#E19463;margin-bottom:5px}.dhbf .cols a:hover{color:#fff}'
		. '.dhbf .soc{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.dhbf .soc a{display:inline-flex;padding:6px 12px;border-radius:999px;border:1px solid rgba(246,239,230,.2);color:#F6EFE6;font-size:12.5px;margin:0}'
		. '.dhbf .bot{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;padding:18px 0 calc(22px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(246,239,230,.1);font-size:12.5px;color:rgba(246,239,230,.5)}'
		. '.dhbf .ltr{direction:ltr;unicode-bidi:isolate}</style>';
	echo '<footer class="dhbf" role="contentinfo"><div class="in">'
		. '<div class="cta"><h3>' . ( $ar ? 'خطّط لإقامتك <em>في القاهرة</em>' : 'Plan your stay <em>in Cairo</em>' ) . '</h3><div class="btns">'
		. '<a class="pill wa" href="https://wa.me/201202984444" target="_blank" rel="noopener">' . $L( 'WhatsApp reservations', 'الحجز عبر واتساب' ) . '</a>'
		. '<a class="pill tl" href="tel:+201065390088"><span class="ltr">+20 106 539 0088</span></a></div></div>'
		. '<div class="ba">See you in <em>Cairo</em></div><div class="ba-ar">نراك في القاهرة</div>'
		. '<div class="cols">'
		. '<div><b>DHB Stays</b><span>' . $L( '43 Abd El-Hameed Saeed St, Marouf, Downtown Cairo', '43 شارع عبد الحميد سعيد، معروف، وسط البلد، القاهرة' ) . '</span><div class="soc">'
		. '<a href="https://www.instagram.com/dhbstays/" target="_blank" rel="noopener">Instagram</a><a href="https://www.facebook.com/profile.php?id=61579918651945" target="_blank" rel="noopener">Facebook</a>'
		. '<a href="https://www.airbnb.com/users/profile/1665189531628167389" target="_blank" rel="noopener">Airbnb</a><a href="https://www.booking.com/hotel/eg/dhb-stays-downtown-executive-suites.en-gb.html" target="_blank" rel="noopener">Booking.com</a></div></div>'
		. '<div><b>' . $L( 'Locations', 'مواقعنا' ) . '</b><a href="' . $u( '/downtown-cairo/' ) . '">' . $L( 'Downtown Cairo', 'وسط البلد' ) . '</a><a href="' . $u( '/area/nile-corniche-boulaq/' ) . '">' . $L( 'St. Regis Towers', 'أبراج سانت ريجيس' ) . '</a>'
		. '<a href="' . $u( '/properties/dhb-stays-3br-pyramids-view-villa-at-hadayek-al-ahram/' ) . '">' . $L( 'Pyramids View Villa', 'فيلا بإطلالة على الأهرامات' ) . '</a><a href="' . $u( '/properties/hilton-maadi-urban-apartment/' ) . '">' . $L( 'Hilton Maadi', 'هيلتون المعادي' ) . '</a><a href="' . $u( '/properties/' ) . '">' . $L( 'All properties', 'كل الوحدات' ) . '</a></div>'
		. '<div><b>' . $L( 'Guests', 'للضيوف' ) . '</b><a href="' . $u( '/dhb-services/' ) . '">' . $L( 'Services', 'الخدمات' ) . '</a><a href="' . $u( '/menu/' ) . '">' . $L( 'Restaurant & Bar Menu', 'منيو المطعم والبار' ) . '</a><a href="' . $u( '/blog/' ) . '">' . $L( 'Journal', 'المدونة' ) . '</a><a href="' . $u( '/about/' ) . '">' . $L( 'About', 'من نحن' ) . '</a></div>'
		. '<div><b>' . $L( 'Contact', 'تواصل معنا' ) . '</b><a href="https://wa.me/201202984444" target="_blank" rel="noopener"><span class="ltr">WhatsApp +20 120 298 4444</span></a><a href="tel:+201065390088"><span class="ltr">+20 106 539 0088</span></a><a href="mailto:dhbstayss@outlook.com">dhbstayss@outlook.com</a><a href="' . $u( '/contact/' ) . '">' . $L( 'Contact page', 'صفحة التواصل' ) . '</a></div>'
		. '</div><div class="bot"><span>© ' . esc_html( gmdate( 'Y' ) ) . ' DHB Stays</span><a href="' . $u(  '/privacy-policy/' ) . '">' . $L( 'Privacy policy', 'سياسة الخصوصية' ) . '</a></div>'
		. '</div></footer>';
}, 99 );
