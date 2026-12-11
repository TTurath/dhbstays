"""Curated places around DHB Stays Downtown -> area_pois.json (used by build.py).
Coordinates: OpenStreetMap (Nov 2026) except the far-away sights, which use their published coordinates.
c = sight | museum | eat | cafe | bar | metro | need ; top = headline sight
TA = Tripadvisor rank read in the owner's Chrome on 25 Nov 2026: (rank, list, rating, reviews)
     list: a = Things to do in Cairo, r = Restaurants in Cairo, g = Things to do in Giza
     Chains with several branches (Zooba, Groppi, Abou El Sid, Koshary El Tahrir) are left without a rank.
"""
TA = {
    "Egyptian Museum": (1, "a", 4.5, 13407), "Khan el-Khalili": (2, "a", 4.1, 4366), "Al-Azhar Park": (4, "a", 4.5, 985),
    "Coptic Cairo": (5, "a", 4.5, 2159), "Cairo Citadel": (8, "a", 4.3, 1383), "National Museum of Egyptian Civilization": (9, "a", 4.6, 269),
    "Cairo Tower": (12, "a", 3.9, 1280), "Al-Azhar Mosque": (13, "a", 4.5, 409), "Museum of Islamic Art": (20, "a", 4.6, 159),
    "Al-Muizz Street": (22, "a", 4.6, 289), "Abdeen Palace Museum": (28, "a", 4.1, 99), "Cairo Opera House": (31, "a", 4.2, 154),
    "Aisha Fahmy Palace": (40, "a", 4.7, 11), "Bab Zuweila": (54, "a", 4.4, 45), "Tahrir Square": (93, "a", 3.9, 11),
    "Qasr El Nil Bridge": (110, "a", 3.8, 16), "Giza Pyramids": (1, "g", 4.6, 9455),
    "Koshary Abou Tarek": (1, "r", 4.7, 0), "Bab El-Sharq": (7, "r", 4.8, 0), "Felfela": (50, "r", 3.7, 0), "Kazaz": (54, "r", 4.3, 0),
    "Fasahat Soumaya": (143, "r", 4.1, 0), "Eish wa Malh": (167, "r", 4.2, 0), "Le Bistro": (193, "r", 4.3, 0), "Café Riche": (250, "r", 3.2, 0),
    "Al Horreya": (260, "r", 4.1, 0),
}
import json, math, os

LAT, LNG = 30.0516531, 31.2370675
KX, KY = 111320 * math.cos(math.radians(LAT)), 110852

P = [
    # sights
    ("sight", "Tahrir Square", "ميدان التحرير", 30.044415, 31.235744, 1),
    ("sight", "Qasr El Nil Bridge", "كوبري قصر النيل", 30.043689, 31.229834, 0),
    ("sight", "Cairo Tower", "برج القاهرة", 30.04603, 31.224313, 1),
    ("sight", "Azbakeya Garden", "حديقة الأزبكية", 30.052436, 31.248104, 0),
    ("sight", "Nile Corniche at Maspero", "كورنيش النيل عند ماسبيرو", 30.0532, 31.2300, 0),
    ("sight", "Khan el-Khalili", "خان الخليلي", 30.047773, 31.260994, 1),
    ("sight", "Al-Muizz Street", "شارع المعز", 30.050441, 31.261657, 1),
    ("sight", "Al-Azhar Mosque", "الجامع الأزهر", 30.045734, 31.262676, 0),
    ("sight", "Bab Zuweila", "باب زويلة", 30.042794, 31.257782, 0),
    ("sight", "Cairo Citadel", "قلعة صلاح الدين", 30.0299, 31.2611, 1),
    ("sight", "Al-Azhar Park", "حديقة الأزهر", 30.0408, 31.2647, 0),
    ("sight", "Coptic Cairo", "مصر القديمة (القاهرة القبطية)", 30.0053, 31.2302, 1),
    ("sight", "Giza Pyramids", "أهرامات الجيزة", 29.9792, 31.1342, 1),
    # museums & culture
    ("museum", "Egyptian Museum", "المتحف المصري", 30.047847, 31.233602, 1),
    ("museum", "Museum of Islamic Art", "متحف الفن الإسلامي", 30.044652, 31.252722, 1),
    ("museum", "Abdeen Palace Museum", "متحف قصر عابدين", 30.043405, 31.247833, 0),
    ("museum", "Royal Carriages Museum", "متحف المركبات الملكية", 30.05546, 31.231067, 0),
    ("museum", "Cairo Opera House", "دار الأوبرا المصرية", 30.042475, 31.22369, 0),
    ("museum", "Museum of Egyptian Modern Art", "متحف الفن المصري الحديث", 30.042805, 31.223078, 0),
    ("museum", "Aisha Fahmy Palace", "قصر عائشة فهمي", 30.059019, 31.225004, 0),
    ("museum", "Zawya Cinema", "سينما زاوية", 30.055615, 31.244528, 0),
    ("museum", "Rawabet Townhouse Theater", "مسرح روابط", 30.049453, 31.237981, 0),
    ("museum", "Contemporary Image Collective", "مركز الصورة المعاصرة", 30.049834, 31.240308, 0),
    ("museum", "Institute for Arabic Music", "معهد الموسيقى العربية", 30.054512, 31.239388, 0),
    ("museum", "National Theatre", "المسرح القومي", 30.051648, 31.249597, 0),
    ("museum", "National Museum of Egyptian Civilization", "المتحف القومي للحضارة المصرية", 30.0083, 31.2481, 1),
    ("museum", "Grand Egyptian Museum", "المتحف المصري الكبير", 29.9946, 31.1196, 1),
    # restaurants
    ("eat", "Koshary Abou Tarek", "كشري أبو طارق", 30.050087, 31.2379293, 0),
    ("eat", "Bab El-Sharq", "باب الشرق", 30.046253, 31.23257, 0),
    ("eat", "Felfela", "فلفلة", 30.046583, 31.238197, 0),
    ("eat", "Eish wa Malh", "عيش وملح", 30.051022, 31.243695, 0),
    ("eat", "Fasahat Soumaya", "فسحة سمية", 30.045853, 31.24029, 0),
    ("eat", "Kazaz", "كزاز", 30.046819, 31.241459, 0),
    ("eat", "Gad", "جاد", 30.0528, 31.242912, 0),
    ("eat", "Koshary El Tahrir", "كشري التحرير", 30.044492, 31.238332, 0),
    ("eat", "Prince Restaurant", "مطعم البرنس", 30.046915, 31.241433, 0),
    ("eat", "Alfi Bek", "مطعم ألفي بك", 30.053488, 31.2435, 0),
    ("eat", "Tom and Basal", "توم آند بصل", 30.046242, 31.237463, 0),
    ("eat", "Rouh Beirut", "روح بيروت", 30.044626, 31.237037, 0),
    ("eat", "Le Bistro", "لو بيسترو", 30.045661, 31.240756, 0),
    ("eat", "Abou El Sid (Zamalek)", "أبو السيد (الزمالك)", 30.059444, 31.224249, 0),
    # cafés & sweets
    ("cafe", "Café Riche", "مقهى ريش", 30.046968, 31.238239, 0),
    ("cafe", "Groppi", "جروبي", 30.047602, 31.238069, 0),
    ("cafe", "Zahret El Bustan", "زهرة البستان", 30.046877, 31.238698, 0),
    ("cafe", "El Abd Patisserie", "حلواني العبد", 30.04951, 31.239911, 0),
    ("cafe", "b.laban", "ب.لبن", 30.05163, 31.241397, 0),
    ("cafe", "Kunst Gallery & Café", "كونست جاليري وكافيه", 30.049914, 31.242014, 0),
    ("cafe", "Eugénie Café", "أوجيني كافيه", 30.048468, 31.234772, 0),
    ("cafe", "Mazzika", "مزيكا", 30.048307, 31.243018, 0),
    # bars & rooftops
    ("bar", "Al Horreya", "مقهى الحرية", 30.045226, 31.24046, 0),
    ("bar", "Mazeej Balad Rooftop", "مزيج بلد روف", 30.048083, 31.236563, 0),
    ("bar", "Greek Club terrace", "النادي اليوناني", 30.047557, 31.238335, 0),
    ("bar", "Jamaica Bar", "بار جامايكا", 30.047496, 31.242202, 0),
    ("bar", "Pier 88 (Nile boat)", "بير ٨٨ (مركب في النيل)", 30.053197, 31.227428, 0),
    # metro
    ("metro", "Nasser · Lines 1 & 3", "ناصر · خط ١ و٣", 30.053557, 31.238802, 0),
    ("metro", "Orabi · Line 1", "عرابي · خط ١", 30.057332, 31.242538, 0),
    ("metro", "Sadat · Lines 1 & 2", "السادات · خط ١ و٢", 30.043948, 31.235378, 0),
    ("metro", "Attaba · Lines 2 & 3", "العتبة · خط ٢ و٣", 30.05243, 31.246899, 0),
    ("metro", "Mohamed Naguib · Line 2", "محمد نجيب · خط ٢", 30.045392, 31.244276, 0),
    ("metro", "Maspero · Line 3", "ماسبيرو · خط ٣", 30.055491, 31.23221, 0),
    ("metro", "Ramses / Al Shohadaa · Lines 1 & 2", "رمسيس / الشهداء · خط ١ و٢", 30.061851, 31.246017, 0),
    # essentials
    ("need", "ATM", "ماكينة صرف", 30.051197, 31.238719, 0),
    ("need", "Mini-market", "ماركت", 30.051447, 31.238898, 0),
    ("need", "Pharmacy", "صيدلية", 30.048618, 31.235643, 0),
    ("need", "Talaat Harb Mall", "طلعت حرب مول", 30.050186, 31.239909, 0),
    ("need", "Bank (Crédit Agricole)", "بنك كريدي أجريكول", 30.048072, 31.238993, 0),
    ("need", "Cairo International Airport", "مطار القاهرة الدولي", 30.1114, 31.4139, 0),
]

out = []
for c, n, a, la, lo, top in P:
    out.append({"c": c, "n": n, "a": a, "lat": la, "lng": lo, "x": round((lo - LNG) * KX), "y": round(-(la - LAT) * KY), "top": top, **({"ta": list(TA[n])} if n in TA else {})})
here = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(here, "area_pois.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print(len(out), "places")
