"""Idempotent seed & enrichment module.

Preserves all existing user data, stories, characters, places, and images.
Populates fresh databases with well-sourced sample records and backfills new
bilingual, map, timeline, chapter, artifact, monument, and dynasty metadata
only when those new fields are empty.
"""
import json
import db as dbm
from helpers import split_scenes


def _j(obj):
    return json.dumps(obj, ensure_ascii=False)


def _chapters_from_story_content(content, hi_chapters=None, en_titles=None, hi_titles=None, date_labels=None, place_ids=None, notes=None):
    parts = split_scenes(content)
    rows = []
    for idx, text in enumerate(parts):
        rows.append({
            "chapter_order": idx + 1,
            "title_en": (en_titles[idx] if en_titles and idx < len(en_titles) else f"Chapter {idx + 1}"),
            "title_hi": (hi_titles[idx] if hi_titles and idx < len(hi_titles) else f"अध्याय {idx + 1}"),
            "content_en": text,
            "content_hi": (hi_chapters[idx] if hi_chapters and idx < len(hi_chapters) else ""),
            "event_date_label": (date_labels[idx] if date_labels and idx < len(date_labels) else ""),
            "place_id": (place_ids[idx] if place_ids and idx < len(place_ids) else None),
            "uncertainty_note": (notes[idx] if notes and idx < len(notes) else ""),
        })
    return rows


DEFAULT_SETTINGS = {
    "site_name": "Bhartiye Itihas",
    "tagline": "Walk through the stories, heroes and places of Bharat.",
    "hero_heading_en": "Bhartiye Itihas",
    "hero_heading_hi": "भारतीय इतिहास",
    "hero_subtitle_en": "Explore India's epics, forts, timelines, and heritage with verified references.",
    "hero_subtitle_hi": "स्रोत-आधारित संदर्भों के साथ भारत के महाकाव्यों, दुर्गों, कालक्रम और विरासत को जानें।",
    "featured_badge_en": "Featured Story",
    "featured_badge_hi": "प्रमुख कथा",
    "featured_note_en": "Begin with our chronological journey through Swarajya.",
    "featured_note_hi": "स्वराज्य के कालक्रम की प्रमुख कथा से अपनी यात्रा आरंभ करें।",
    "stories_title": "Chronological Stories & Epics",
    "stories_intro": "Read or listen chapter by chapter in English and Hindi, organized across yugs and historical eras.",
    "places_title": "Sacred and Historic Places",
    "places_intro": "Explore the forts, cities, battlefields and sacred sites on the interactive map of Bharat.",
    "characters_title": "Heroes, Thinkers & Rulers",
    "characters_intro": "Discover the lives, ideas, and historical context of key figures across eras.",
    "timeline_title": "Chronological Yug & Era Timeline",
    "timeline_intro": "Select an era to explore rulers, events, stories, dynasties, and linked map journeys.",
    "map_title": "Interactive Historical Map of Bharat",
    "map_intro": "Filter by era, category, character, or site type. Click any pin for bilingual notes, photos, sources, and directions.",
    "quiz_title": "Knowledge & Revision Quiz",
    "quiz_intro": "Test your understanding and earn completion badges.",
    "audio_default_rate": "1.0",
    "audio_tts_enabled": "1",
}


def ensure_seed_data(force=False):
    """Ensure baseline lookups and rich sample data exist without overwriting user edits."""
    done = dbm.qval("SELECT v FROM settings WHERE k='seed_v2_done'")
    if done == "1" and not force:
        return

    # 1. Periods (Yugs & Eras)
    periods_seed = [
        (1, "Ancient India", "ancient-india", "प्राचीन भारत", "Pre-c. 600 BCE – 550 CE (Archaeological & Classical)", "#b9893d",
         "Early Indian civilizations, Janapadas, Mauryan and Gupta eras.",
         "प्रारंभिक भारतीय सभ्यताएँ, जनपद, मौर्य और गुप्त काल।"),
        (2, "Treta Yuga (traditional)", "treta-yuga", "त्रेता युग (परंपरागत)", "Traditional epic chronology (Ramayana)", "#e07b17",
         "Traditional epic period of the Valmiki Ramayana; dates vary across scholarly and traditional interpretations.",
         "वाल्मीकि रामायण की परंपरागत महाकाव्य अवधि; इसकी तिथियाँ परंपरा और इतिहासकारों में भिन्न मानी जाती हैं।"),
        (3, "Dvapara Yuga (traditional)", "dvapara-yuga", "द्वापर युग (परंपरागत)", "Traditional epic chronology (Mahabharata)", "#c9a24b",
         "Traditional epic period of the Mahabharata and Kurukshetra; modern archaeology dates Painted Grey Ware sites around c. 1200–600 BCE.",
         "महाभारत और कुरुक्षेत्र की परंपरागत महाकाव्य अवधि; आधुनिक पुरातत्व चित्रित धूसर मृदभांड स्थलों को लगभग 1200–600 ईसा पूर्व मानता है।"),
        (4, "Medieval India", "medieval-india", "मध्यकालीन भारत", "c. 600 CE – 1600 CE", "#8f5130",
         "Regional kingdoms, Bhakti movement, temple architecture, and frontier conflicts.",
         "क्षेत्रीय राज्य, भक्ति आंदोलन, मंदिर स्थापत्य और मध्यकालीन संघर्ष।"),
        (5, "1600s CE (Swarajya era)", "swarajya-era", "1600 ईस्वी (स्वराज्य काल)", "1630 – 1707 CE (Documented History)", "#a8321f",
         "Well-documented Maratha Swarajya era under Chhatrapati Shivaji Maharaj and Chhatrapati Sambhaji Maharaj.",
         "छत्रपति शिवाजी महाराज और छत्रपति संभाजी महाराज के नेतृत्व में सुप्रमाणित मराठा स्वराज्य काल।"),
    ]
    for sort_order, name, slug, name_hi, time_range, theme_color, desc_en, desc_hi in periods_seed:
        row = dbm.qone("SELECT id FROM periods WHERE name=%s", [name])
        if not row:
            dbm.qexec(
                "INSERT INTO periods (name,sort_order,slug,name_hi,time_range,theme_color,description_en,description_hi,is_published) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [name, sort_order, slug, name_hi, time_range, theme_color, desc_en, desc_hi],
            )
        else:
            dbm.qexec(
                "UPDATE periods SET slug=COALESCE(NULLIF(slug,''),%s), name_hi=COALESCE(NULLIF(name_hi,''),%s), "
                "time_range=COALESCE(NULLIF(time_range,''),%s), theme_color=COALESCE(NULLIF(theme_color,''),%s), "
                "description_en=COALESCE(NULLIF(description_en,''),%s), description_hi=COALESCE(NULLIF(description_hi,''),%s) WHERE id=%s",
                [slug, name_hi, time_range, theme_color, desc_en, desc_hi, row["id"]],
            )

    period_by_slug = {r["slug"]: r["id"] for r in dbm.qall("SELECT id, slug FROM periods") if r.get("slug")}

    # 2. Place types
    types_seed = [
        ("Battlefield", "battlefield", "युद्धभूमि", "shield"),
        ("City", "city", "नगर", "city"),
        ("Fort", "fort", "दुर्ग / किला", "fort"),
        ("Kingdom", "kingdom", "राज्य", "crown"),
        ("River", "river", "नदी", "waves"),
        ("Sacred site", "sacred-site", "तीर्थ स्थल", "lotus"),
        ("Temple", "temple", "मंदिर", "temple"),
        ("Town", "town", "कस्बा / नगर", "pin"),
    ]
    for name, slug, name_hi, icon in types_seed:
        row = dbm.qone("SELECT id FROM place_types WHERE name=%s", [name])
        if not row:
            dbm.qexec("INSERT INTO place_types (name,slug,name_hi,icon) VALUES (%s,%s,%s,%s)", [name, slug, name_hi, icon])
        else:
            dbm.qexec(
                "UPDATE place_types SET slug=COALESCE(NULLIF(slug,''),%s), name_hi=COALESCE(NULLIF(name_hi,''),%s), "
                "icon=COALESCE(NULLIF(icon,''),%s) WHERE id=%s",
                [slug, name_hi, icon, row["id"]],
            )

    type_by_name = {r["name"]: r["id"] for r in dbm.qall("SELECT id, name FROM place_types")}

    # 3. Categories (preserve existing; create if fresh)
    cats_seed = [
        ("Ramayana", "ramayana", "रामायण", "The journey of Shri Ram, Mata Sita and Shri Hanuman.",
         "श्री राम, माता सीता और श्री हनुमान की धर्म और कर्तव्य यात्रा।", "bow", 1),
        ("Mahabharata", "mahabharata", "महाभारत", "The great war of Kurukshetra and the wisdom of Shri Krishna.",
         "कुरुक्षेत्र का महायुद्ध और श्रीकृष्ण द्वारा दिया गया गीता ज्ञान।", "chakra", 2),
        ("Chhatrapati Shivaji Maharaj", "shivaji-maharaj", "छत्रपति शिवाजी महाराज",
         "The founder of Swarajya and his forts, battles and ideals.",
         "स्वराज्य के संस्थापक छत्रपति शिवाजी महाराज के दुर्ग, नीति और आदर्श।", "fort", 3),
        ("Chhatrapati Sambhaji Maharaj", "sambhaji-maharaj", "छत्रपति संभाजी महाराज",
         "The second Chhatrapati and his fight to protect Swarajya.",
         "द्वितीय छत्रपति संभाजी महाराज का विद्वतापूर्ण नेतृत्व और स्वराज्य रक्षा संघर्ष।", "sword", 4),
    ]
    for name, slug, name_hi, desc_en, desc_hi, icon, sort_order in cats_seed:
        row = dbm.qone("SELECT id FROM categories WHERE slug=%s", [slug])
        if not row:
            dbm.qexec(
                "INSERT INTO categories (name,slug,description,heading,name_hi,description_en,description_hi,icon,sort_order,is_published) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [name, slug, desc_en, name, name_hi, desc_en, desc_hi, icon, sort_order],
            )
        else:
            dbm.qexec(
                "UPDATE categories SET heading=COALESCE(NULLIF(heading,''),name), name_hi=COALESCE(NULLIF(name_hi,''),%s), "
                "description_en=COALESCE(NULLIF(description_en,''),COALESCE(description,%s)), "
                "description_hi=COALESCE(NULLIF(description_hi,''),%s), icon=COALESCE(NULLIF(icon,''),%s), "
                "sort_order=CASE WHEN sort_order=0 THEN %s ELSE sort_order END WHERE id=%s",
                [name_hi, desc_en, desc_hi, icon, sort_order, row["id"]],
            )

    cat_by_slug = {r["slug"]: r["id"] for r in dbm.qall("SELECT id, slug FROM categories")}

    # 4. Places enrichment / fresh seed
    places_seed = [
        {
            "name": "Ayodhya", "slug": "ramayana", "period": "treta-yuga", "type": "City",
            "location": "Uttar Pradesh, India", "name_hi": "अयोध्या", "location_hi": "उत्तर प्रदेश, भारत",
            "lat": 26.7922, "lng": 82.1998, "coord_precision": "exact",
            "desc_en": "Historic city on the Sarayu river, described in the Valmiki Ramayana as the capital of Kosala and birthplace of Shri Ram.",
            "desc_hi": "सरयू नदी के तट पर बसा ऐतिहासिक नगर, जिसे वाल्मीकि रामायण में कोसल की राजधानी और श्री राम की जन्मभूमि बताया गया है।",
            "uncertainty": "Modern Ayodhya (Uttar Pradesh) is firmly located, while epic-era urban dates remain a matter of textual tradition and ongoing archaeological discussion.",
            "sources": [
                {"label": "Valmiki Ramayana (Bala & Ayodhya Kanda) - BORI Critical Edition", "url": "https://en.wikipedia.org/wiki/Ayodhya"},
                {"label": "Archaeological & Historical Overview - Ayodhya (Wikipedia Refs)", "url": "https://en.wikipedia.org/wiki/Ayodhya#History"},
            ],
        },
        {
            "name": "Lanka", "slug": "ramayana", "period": "treta-yuga", "type": "Kingdom",
            "location": "Traditionally linked with Sri Lanka", "name_hi": "लंका", "location_hi": "परंपरागत रूप से श्रीलंका से संबद्ध",
            "lat": 7.8731, "lng": 80.7718, "coord_precision": "traditional",
            "desc_en": "Island kingdom described in the Ramayana as Ravana's capital across the southern ocean.",
            "desc_hi": "रामायण में वर्णित समुद्र पार स्थित रावण की राजधानी लंका।",
            "uncertainty": "Traditional and literary identification links epic Lanka with modern Sri Lanka, though exact epic-period boundaries and sites are debated among scholars.",
            "sources": [
                {"label": "Valmiki Ramayana (Sundara & Yuddha Kanda)", "url": "https://en.wikipedia.org/wiki/Lanka"},
            ],
        },
        {
            "name": "Kurukshetra", "slug": "mahabharata", "period": "dvapara-yuga", "type": "Battlefield",
            "location": "Haryana, India", "name_hi": "कुरुक्षेत्र", "location_hi": "हरियाणा, भारत",
            "lat": 29.9695, "lng": 76.8783, "coord_precision": "exact",
            "desc_en": "Sacred plain in Haryana celebrated in the Mahabharata as Dharmakshetra, the battlefield where the Bhagavad Gita was spoken.",
            "desc_hi": "हरियाणा स्थित पवित्र भूमि जिसे महाभारत में धर्मक्षेत्र कहा गया है, जहाँ श्रीकृष्ण ने अर्जुन को गीता का उपदेश दिया।",
            "uncertainty": "The geographical region of Kurukshetra is well established; the historicity and exact century of the Mahabharata war vary across textual and archaeological studies.",
            "sources": [
                {"label": "Mahabharata (Bhishma Parva) - BORI Critical Edition", "url": "https://en.wikipedia.org/wiki/Kurukshetra"},
            ],
        },
        {
            "name": "Hastinapur", "slug": "mahabharata", "period": "dvapara-yuga", "type": "City",
            "location": "Uttar Pradesh, India", "name_hi": "हस्तिनापुर", "location_hi": "उत्तर प्रदेश, भारत",
            "lat": 29.1585, "lng": 77.9977, "coord_precision": "exact",
            "desc_en": "Ancient town in Meerut district, Uttar Pradesh, identified as the Kuru capital in the Mahabharata and excavated for Painted Grey Ware culture.",
            "desc_hi": "उत्तर प्रदेश के मेरठ जिले में स्थित प्राचीन नगर, जिसे महाभारत में कुरु वंश की राजधानी बताया गया है और जहाँ पुरातत्व उत्खनन हुए हैं।",
            "uncertainty": "B. B. Lal's 1950–52 excavations revealed Painted Grey Ware layers (c. 1st millennium BCE); connecting specific epic events to stratigraphic layers remains scholarly hypothesis.",
            "sources": [
                {"label": "B. B. Lal Excavations at Hastinapura (ASI Ancient India No. 10-11)", "url": "https://en.wikipedia.org/wiki/Hastinapur"},
            ],
        },
        {
            "name": "Raigad Fort", "slug": "shivaji-maharaj", "period": "swarajya-era", "type": "Fort",
            "location": "Raigad district, Maharashtra", "name_hi": "रायगढ़ दुर्ग", "location_hi": "रायगढ़ जिला, महाराष्ट्र",
            "lat": 18.2347, "lng": 73.4464, "coord_precision": "exact",
            "desc_en": "Hill fortress in the Sahyadris chosen by Chhatrapati Shivaji Maharaj as the capital of Swarajya, where his royal coronation took place on 6 June 1674.",
            "desc_hi": "सह्याद्रि पर्वत श्रृंखला में स्थित दुर्ग, जिसे छत्रपति शिवाजी महाराज ने स्वराज्य की राजधानी बनाया और जहाँ 6 जून 1674 को उनका राज्याभिषेक हुआ।",
            "uncertainty": "Well-documented 17th-century Maratha capital maintained by the Archaeological Survey of India.",
            "sources": [
                {"label": "Jadunath Sarkar - Shivaji and His Times", "url": "https://en.wikipedia.org/wiki/Raigad_Fort"},
                {"label": "Archaeological Survey of India - Raigad Fort", "url": "https://asi.nic.in/"},
            ],
        },
        {
            "name": "Pratapgad Fort", "slug": "shivaji-maharaj", "period": "swarajya-era", "type": "Fort",
            "location": "Satara district, Maharashtra", "name_hi": "प्रतापगढ़ दुर्ग", "location_hi": "सातारा जिला, महाराष्ट्र",
            "lat": 17.9347, "lng": 73.5784, "coord_precision": "exact",
            "desc_en": "Mountain fort near Mahabaleshwar commissioned in 1656; site of the historic November 1659 encounter between Shivaji Maharaj and Afzal Khan.",
            "desc_hi": "महाबलेश्वर के निकट 1656 में निर्मित पर्वतीय दुर्ग, जहाँ नवंबर 1659 में शिवाजी महाराज और अफ़ज़ल खान का ऐतिहासिक सामना हुआ।",
            "uncertainty": "Date of the Pratapgad encounter (10 November 1659 O.S.) is well attested in Maratha and Bijapur records, though details of the private meeting vary slightly across chronicles.",
            "sources": [
                {"label": "Sabhasad Bakhar & Jadunath Sarkar - Battle of Pratapgad", "url": "https://en.wikipedia.org/wiki/Pratapgad"},
            ],
        },
        {
            "name": "Sinhagad Fort", "slug": "shivaji-maharaj", "period": "swarajya-era", "type": "Fort",
            "location": "Pune district, Maharashtra", "name_hi": "सिंहगढ़ दुर्ग", "location_hi": "पुणे जिला, महाराष्ट्र",
            "lat": 18.3663, "lng": 73.7559, "coord_precision": "exact",
            "desc_en": "Formerly known as Kondhana, recaptured in February 1670 in a daring night assault led by Subhedar Tanaji Malusare, who fell in battle.",
            "desc_hi": "पूर्व नाम कोंढाणा; फरवरी 1670 में सूबेदार तानाजी मालुसरे के नेतृत्व में रात्रि आक्रमण से पुनः जीता गया दुर्ग।",
            "uncertainty": "The February 1670 battle is historically attested; the popular ballad detail about the monitor lizard (ghorpad) comes from later powada oral tradition.",
            "sources": [
                {"label": "Jedhe Shakavali & Maharashtra State Gazetteer - Sinhagad", "url": "https://en.wikipedia.org/wiki/Sinhagad"},
            ],
        },
        {
            "name": "Purandar Fort", "slug": "sambhaji-maharaj", "period": "swarajya-era", "type": "Fort",
            "location": "Pune district, Maharashtra", "name_hi": "पुरंदर दुर्ग", "location_hi": "पुणे जिला, महाराष्ट्र",
            "lat": 18.2825, "lng": 73.9728, "coord_precision": "exact",
            "desc_en": "Twin-hill fort where Chhatrapati Sambhaji Maharaj was born on 14 May 1657, and site of the 1665 siege and Treaty of Purandar.",
            "desc_hi": "14 मई 1657 को छत्रपति संभाजी महाराज की जन्मस्थली तथा 1665 की पुरंदर संधि का ऐतिहासिक स्थल।",
            "uncertainty": "Well-documented fort in Mughal and Maratha contemporary records.",
            "sources": [
                {"label": "Jedhe Shakavali & Treaty of Purandar (1665)", "url": "https://en.wikipedia.org/wiki/Purandar_Fort"},
            ],
        },
        {
            "name": "Sangameshwar", "slug": "sambhaji-maharaj", "period": "swarajya-era", "type": "Town",
            "location": "Ratnagiri district, Maharashtra", "name_hi": "संगमेश्वर", "location_hi": "रत्नागिरी जिला, महाराष्ट्र",
            "lat": 17.1636, "lng": 73.5517, "coord_precision": "exact",
            "desc_en": "Confluence town in Konkan where Chhatrapati Sambhaji Maharaj and Kavi Kalash were captured in February 1689 during Mughal commander Muqarrab Khan's raid.",
            "desc_hi": "कोंकण स्थित संगम नगर जहाँ फरवरी 1689 में मुगल सेनानायक मुकर्रब खान के आकस्मिक आक्रमण में छत्रपति संभाजी महाराज और कवि कलश बंदी बनाए गए।",
            "uncertainty": "Capture date (early February 1689) and execution in March 1689 are documented in Maasir-i-Alamgiri and Maratha records.",
            "sources": [
                {"label": "Kamal Gokhale - Chhatrapati Sambhaji", "url": "https://en.wikipedia.org/wiki/Sangameshwar"},
            ],
        },
    ]

    for idx, ps in enumerate(places_seed, start=1):
        cid = cat_by_slug.get(ps["slug"])
        pid = period_by_slug.get(ps["period"])
        tid = type_by_name.get(ps["type"])
        row = dbm.qone("SELECT id FROM places WHERE name=%s", [ps["name"]])
        if not row:
            dbm.qexec(
                "INSERT INTO places (category_id,name,location,description,period_id,type_id,heading,name_hi,location_hi,"
                "description_en,description_hi,lat,lng,coord_precision,sources_json,uncertainty_note,is_published,sort_order) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s)",
                [cid, ps["name"], ps["location"], ps["desc_en"], pid, tid, ps["name"], ps["name_hi"], ps["location_hi"],
                 ps["desc_en"], ps["desc_hi"], ps["lat"], ps["lng"], ps["coord_precision"], _j(ps["sources"]), ps["uncertainty"], idx],
            )
        else:
            dbm.qexec(
                "UPDATE places SET period_id=COALESCE(period_id,%s), type_id=COALESCE(type_id,%s), "
                "heading=COALESCE(NULLIF(heading,''),name), name_hi=COALESCE(NULLIF(name_hi,''),%s), "
                "location_hi=COALESCE(NULLIF(location_hi,''),%s), "
                "description_en=COALESCE(NULLIF(description_en,''),COALESCE(description,%s)), "
                "description_hi=COALESCE(NULLIF(description_hi,''),%s), "
                "lat=COALESCE(lat,%s), lng=COALESCE(lng,%s), "
                "coord_precision=COALESCE(NULLIF(coord_precision,''),%s), "
                "sources_json=COALESCE(NULLIF(sources_json,''),%s), "
                "uncertainty_note=COALESCE(NULLIF(uncertainty_note,''),%s), "
                "sort_order=CASE WHEN sort_order=0 THEN %s ELSE sort_order END WHERE id=%s",
                [pid, tid, ps["name_hi"], ps["location_hi"], ps["desc_en"], ps["desc_hi"],
                 ps["lat"], ps["lng"], ps["coord_precision"], _j(ps["sources"]), ps["uncertainty"], idx, row["id"]],
            )

    place_by_name = {r["name"]: r["id"] for r in dbm.qall("SELECT id, name FROM places")}

    # 5. Characters seed / enrichment
    chars_seed = [
        ("Shri Ram", "ramayana", "treta-yuga", "श्री राम", "Maryada Purushottam, the ideal king", "मर्यादा पुरुषोत्तम, आदर्श राजा",
         "Prince of Ayodhya and the hero of the Ramayana.", "अयोध्या के राजकुमार और रामायण के नायक।",
         "Born in the Ikshvaku dynasty to King Dasharatha and Queen Kaushalya, Shri Ram upheld dharma and his father's word by accepting fourteen years of forest exile.",
         "इक्ष्वाकु वंश में राजा दशरथ और माता कौशल्या के पुत्र श्री राम ने पिता के वचन और धर्म की रक्षा के लिए चौदह वर्ष का वनवास स्वीकार किया।",
         "Calm under hardship, devoted to truth, compassionate toward allies and citizens alike.",
         "संकट में शांत, सत्यनिष्ठ और प्रजा तथा मित्रों के प्रति करुणावान।",
         "Traditional epic figure (Treta Yuga)", "Epic narrative in Valmiki Ramayana; historical dating is not established by contemporary inscriptions.",
         [{"label": "Valmiki Ramayana (Critical Edition, Oriental Institute Baroda)", "url": "https://en.wikipedia.org/wiki/Rama"}]),
        ("Mata Sita", "ramayana", "treta-yuga", "माता सीता", "Daughter of Mithila, wife of Shri Ram", "मिथिला की राजकुमारी, श्री राम की अर्धांगिनी",
         "Princess of Mithila, known for her courage and patience.", "मिथिला की राजकुमारी, साहस, धैर्य और मर्यादा की प्रतीक।",
         "Raised by King Janaka of Videha, Mata Sita chose to share Shri Ram's exile and stood resolute during captivity in Ashoka Vatika.",
         "विदेह के राजा जनक द्वारा पालित माता सीता ने स्वेच्छा से वनवास का मार्ग चुना और लंका में अडिग साहस का परिचय दिया।",
         "Steadfast, dignified, compassionate, and fearless against injustice.",
         "दृढ़निश्चयी, गरिमामयी, करुणामयी और अन्याय के सामने निर्भीक।",
         "Traditional epic figure (Treta Yuga)", "Epic narrative from Valmiki Ramayana and regional traditions.",
         [{"label": "Valmiki Ramayana - Ayodhya & Sundara Kanda", "url": "https://en.wikipedia.org/wiki/Sita"}]),
        ("Shri Hanuman", "ramayana", "treta-yuga", "श्री हनुमान", "Devotee of Shri Ram, son of the wind", "श्री राम के अनन्य भक्त, पवनपुत्र",
         "Mighty Vanar hero of the Ramayana.", "रामायण के महाबलशाली वानर वीर और श्री राम के दूत।",
         "Minister to Sugriva who leaped across the ocean to Lanka, located Mata Sita, and served as a pillar of strength in the war.",
         "सुग्रीव के मंत्री जिन्होंने समुद्र लांघकर लंका में माता सीता का पता लगाया और युद्ध में निर्णायक भूमिका निभाई।",
         "Humble, fearless, swift-minded, and unconditionally devoted to service.",
         "विनम्र, निर्भीक, बुद्धिमान और निष्काम सेवा के प्रतीक।",
         "Traditional epic figure (Treta Yuga)", "Epic tradition; revered across South and Southeast Asia.",
         [{"label": "Valmiki Ramayana - Kishkindha & Sundara Kanda", "url": "https://en.wikipedia.org/wiki/Hanuman"}]),
        ("Shri Krishna", "mahabharata", "dvapara-yuga", "श्री कृष्ण", "Charioteer, guide and speaker of the Gita", "सारथी, मार्गदर्शक एवं गीता के उपदेशक",
         "Prince of the Yadavas who guided the Pandavas.", "यादव कुल के नायक जिन्होंने पांडवों को धर्म का मार्ग दिखाया।",
         "Born in Mathura and raised in Vrindavan, Shri Krishna later guided Dwaraka and served as Arjuna's charioteer at Kurukshetra, speaking the Bhagavad Gita.",
         "मथुरा में जन्मे और वृंदावन में पले श्री कृष्ण द्वारका के मार्गदर्शक बने तथा कुरुक्षेत्र में अर्जुन के सारथी के रूप में गीता का उपदेश दिया।",
         "Wise diplomat, compassionate teacher, calm strategist in crisis.",
         "दूरदर्शी कूटनीतिज्ञ, करुणाशील गुरु और संकट में शांत रणनीतिकार।",
         "Traditional epic figure (Dvapara Yuga)", "Textual tradition in the Mahabharata, Harivamsa, and Puranas; scholarly estimates of any historical core vary.",
         [{"label": "Mahabharata & Bhagavad Gita - BORI Critical Edition", "url": "https://en.wikipedia.org/wiki/Krishna"}]),
        ("Arjuna", "mahabharata", "dvapara-yuga", "अर्जुन", "The great archer of the Pandavas", "पांडवों के सर्वश्रेष्ठ धनुर्धर",
         "Third of the Pandava brothers.", "पाँच पांडवों में तृतीय तथा गांडीवधारी योद्धा।",
         "Trained by Dronacharya, Arjuna won Draupadi's swayamvara and wrestled with deep moral doubt at Kurukshetra before receiving the Gita.",
         "द्रोणाचार्य के शिष्य अर्जुन ने कुरुक्षेत्र में कर्तव्य और करुणा के द्वंद्व के बाद श्री कृष्ण से गीता ज्ञान प्राप्त किया।",
         "Focused, disciplined, reflective, and deeply questioning of moral duty.",
         "एकाग्र, अनुशासित, चिंतनशील और कर्तव्य के प्रति संवेदनशील।",
         "Traditional epic figure (Dvapara Yuga)", "Epic narrative in the Mahabharata.",
         [{"label": "Mahabharata - Adi & Bhishma Parva", "url": "https://en.wikipedia.org/wiki/Arjuna"}]),
        ("Bhishma", "mahabharata", "dvapara-yuga", "भीष्म पितामह", "The grandsire of the Kuru family", "कुरु वंश के पितामह",
         "Elder of the Kuru house who took a lifelong vow.", "कुरु कुल के ज्येष्ठ अभिभावक जिन्होंने आजीवन ब्रह्मचर्य की भीष्म प्रतिज्ञा ली।",
         "Son of King Shantanu and Ganga, Devavrata renounced the throne for his father's happiness and defended Hastinapur across generations.",
         "महाराज शांतनु और गंगा के पुत्र देवव्रत ने पिता के सुख हेतु सिंहासन त्यागा और जीवन भर हस्तिनापुर की रक्षा की।",
         "Unbreakable in vow, torn between loyalty to the throne and conscience.",
         "प्रतिज्ञा के अटल, राजनिष्ठा और धर्म के द्वंद्व से जूझते हुए पितामह।",
         "Traditional epic figure (Dvapara Yuga)", "Epic narrative in the Mahabharata (Bhishma & Shanti Parva).",
         [{"label": "Mahabharata - Shanti Parva", "url": "https://en.wikipedia.org/wiki/Bhishma"}]),
        ("Chhatrapati Shivaji Maharaj", "shivaji-maharaj", "swarajya-era", "छत्रपति शिवाजी महाराज", "Founder of Swarajya", "स्वराज्य के संस्थापक",
         "Born in 1630, crowned Chhatrapati in 1674 at Raigad.", "1630 में जन्म, 1674 में रायगढ़ में छत्रपति के रूप में राज्याभिषेक।",
         "Born at Shivneri Fort to Shahaji Raje and Rajmata Jijabai, Shivaji Maharaj built a resilient state of forts, a strong navy, and inclusive civil governance (Ashtapradhan).",
         "शिवनेरी दुर्ग में शाहजी राजे और राजमाता जिजाबाई के यहाँ जन्मे शिवाजी महाराज ने पहाड़ी दुर्गों, सशक्त नौसेना और अष्टप्रधान प्रशासन के बल पर स्वराज्य की स्थापना की।",
         "Strategic, disciplined, protective of peasants and women, respectful of all faiths.",
         "दूरदर्शी रणनीतिकार, अनुशासनप्रिय, किसानों व स्त्रियों के रक्षक और सर्वधर्म समभाव के पक्षधर।",
         "1630 – 1680 CE", "Birth date is recorded in contemporary sources as either 19 February 1630 (widely accepted by Maharashtra govt/Jedhe) or 1627 in a few earlier chronicles.",
         [{"label": "Jadunath Sarkar - Shivaji and His Times", "url": "https://en.wikipedia.org/wiki/Shivaji"},
          {"label": "A. R. Kulkarni - Maharashtra in the Age of Shivaji", "url": "https://en.wikipedia.org/wiki/Shivaji#Administration"}]),
        ("Rajmata Jijabai", "shivaji-maharaj", "swarajya-era", "राजमाता जिजाबाई", "Mother and first teacher of Shivaji Maharaj", "शिवाजी महाराज की माता एवं प्रथम गुरु",
         "Mother of Chhatrapati Shivaji Maharaj.", "छत्रपति शिवाजी महाराज की माता और स्वराज्य की प्रेरणास्रोत।",
         "Daughter of Lakhuji Jadhav of Sindkhed Raja, Jijabai oversaw Shivaji's upbringing in Pune, instilled self-respect and justice, and acted as regent during his Agra journey.",
         "सिंदखेड राजा के लखुजी जाधव की पुत्री जिजाबाई ने पुणे में शिवाजी का मार्गदर्शन किया, न्याय और स्वाभिमान के संस्कार दिए तथा आगरा प्रवास के दौरान शासन संभाला।",
         "Dignified, resolute, spiritually grounded, and fearless mentor.",
         "स्वाभिमानी, दृढ़संकल्पी, न्यायप्रिय और निर्भीक मार्गदर्शिका।",
         "1598 – 1674 CE", "Documented 17th-century historical figure; passed away days after Shivaji Maharaj's coronation in June 1674.",
         [{"label": "Sabhasad Bakhar & Maharashtra Gazetteers", "url": "https://en.wikipedia.org/wiki/Jijabai"}]),
        ("Tanaji Malusare", "shivaji-maharaj", "swarajya-era", "सुबेदार तानाजी मालुसरे", "Commander of Swarajya", "स्वराज्य के वीर सेनानायक",
         "Trusted general of Shivaji Maharaj.", "शिवाजी महाराज के विश्वस्त सहयोगी और सेनानायक।",
         "Childhood companion of Shivaji Maharaj from the Konkan/Maval region who led the daring February 1670 night capture of Kondhana (Sinhagad) and gave his life in victory.",
         "कोंकण और मावल क्षेत्र से जुड़े शिवाजी महाराज के अभिन्न मित्र, जिन्होंने फरवरी 1670 में कोंढाणा (सिंहगढ़) विजय अभियान में वीरगति प्राप्त की।",
         "Fiercely loyal, courageous, leading from the front.",
         "अटूट स्वामीभक्त, साहसी और अग्रिम पंक्ति से नेतृत्व करने वाले योद्धा।",
         "d. February 1670 CE", "Historical capture of Kondhana in 1670 is well documented; folklore ballads added heroic poetic details later.",
         [{"label": "Jedhe Shakavali & Sinhagad Records", "url": "https://en.wikipedia.org/wiki/Tanaji_Malusare"}]),
        ("Chhatrapati Sambhaji Maharaj", "sambhaji-maharaj", "swarajya-era", "छत्रपति संभाजी महाराज", "Second Chhatrapati of Swarajya", "स्वराज्य के द्वितीय छत्रपति",
         "Born in 1657, ruler from 1681 to 1689.", "1657 में जन्म; 1681 से 1689 तक स्वराज्य के छत्रपति।",
         "Born at Purandar Fort, fluent in Sanskrit and regional languages, author of Budhbhushanam, Sambhaji Maharaj defended Swarajya relentlessly against Aurangzeb's Deccan campaign for eight years.",
         "पुरंदर दुर्ग में जन्मे, संस्कृत और कई भाषाओं के विद्वान तथा 'बुधभूषणम्' के रचयिता संभाजी महाराज ने आठ वर्षों तक औरंगज़ेब की विशाल सेना से स्वराज्य की रक्षा की।",
         "Scholarly, unyielding, courageous in adversity, refusing to surrender sovereignty.",
         "प्रखर विद्वान, अडिग, विपरीत परिस्थितियों में अदम्य साहसी।",
         "1657 – 1689 CE", "Well-documented 17th-century ruler in Maratha, Mughal, and European factory records.",
         [{"label": "Kamal Gokhale - Chhatrapati Sambhaji", "url": "https://en.wikipedia.org/wiki/Sambhaji"},
          {"label": "Budhbhushanam (Sanskrit treatise attributed to Sambhaji)", "url": "https://en.wikipedia.org/wiki/Budhbhushanam"}]),
        ("Kavi Kalash", "sambhaji-maharaj", "swarajya-era", "कवि कलश", "Poet and trusted adviser of Sambhaji Maharaj", "कवि और संभाजी महाराज के विश्वस्त मंत्री",
         "Scholar and adviser at the court.", "दरबार के विद्वान, कवि एवं प्रशासनिक सलाहकार।",
         "A Kannauj scholar and poet who served as Chhandogamatya and loyal counselor to Sambhaji Maharaj, sharing his capture at Sangameshwar and martyrdom in 1689.",
         "कन्नौज के विद्वान और कवि जिन्होंने छन्दोगामात्य के रूप में संभाजी महाराज का साथ दिया और 1689 में उन्हीं के साथ बलिदान दिया।",
         "Learned, eloquent, steadfastly loyal until death.",
         "विद्वान, वाक्पटु और अंतिम क्षण तक निष्ठावान।",
         "d. 1689 CE", "Documented in late-17th-century Maratha and Mughal chronicles.",
         [{"label": "Maratha Chronicles & Maasir-i-Alamgiri", "url": "https://en.wikipedia.org/wiki/Kavi_Kalash"}]),
        ("Maharani Yesubai", "sambhaji-maharaj", "swarajya-era", "महारानी येसूबाई", "Queen of Chhatrapati Sambhaji Maharaj", "छत्रपति संभाजी महाराज की महारानी",
         "Queen of Swarajya.", "स्वराज्य की नीतिज्ञ महारानी एवं राजमाता।",
         "Daughter of Pilajirao Shirke and wife of Sambhaji Maharaj, Maharani Yesubai helped guide Raigad's defense in 1689 and preserved Maratha unity during nearly three decades of captivity.",
         "पिलाजीराव शिर्के की पुत्री और संभाजी महाराज की पत्नी महारानी येसूबाई ने 1689 के संकट में रायगढ़ और मराठा नेतृत्व को एकजुट रखने में दूरदर्शिता दिखाई।",
         "Composed, politically astute, resilient guardian of the royal house.",
         "धैर्यशील, दूरदर्शी और कठिन समय में राजवंश की संरक्षिका।",
         "c. 1659 – 1730 CE", "Well-documented in Maratha administrative records and correspondence of Shahu Maharaj's era.",
         [{"label": "Maratha Administrative Records - Yesubai Bhonsale", "url": "https://en.wikipedia.org/wiki/Yesubai"}]),
    ]

    for idx, ch in enumerate(chars_seed, start=1):
        (name, cslug, pslug, name_hi, title_en, title_hi, intro_en, intro_hi, bg_en, bg_hi,
         pers_en, pers_hi, era_label, uncertainty, sources) = ch
        cid = cat_by_slug.get(cslug)
        pid = period_by_slug.get(pslug)
        row = dbm.qone("SELECT id FROM characters WHERE name=%s", [name])
        if not row:
            dbm.qexec(
                "INSERT INTO characters (category_id,name,title,intro,background,personality,period_id,heading,name_hi,title_hi,"
                "intro_en,intro_hi,background_en,background_hi,personality_en,personality_hi,era_label,silhouette_hint,sources_json,uncertainty_note,is_published,sort_order) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s)",
                [cid, name, title_en, intro_en, bg_en, pers_en, pid, name, name_hi, title_hi,
                 intro_en, intro_hi, bg_en, bg_hi, pers_en, pers_hi, era_label, title_en, _j(sources), uncertainty, idx],
            )
        else:
            dbm.qexec(
                "UPDATE characters SET period_id=COALESCE(period_id,%s), heading=COALESCE(NULLIF(heading,''),name), "
                "name_hi=COALESCE(NULLIF(name_hi,''),%s), title_hi=COALESCE(NULLIF(title_hi,''),%s), "
                "intro_en=COALESCE(NULLIF(intro_en,''),COALESCE(intro,%s)), intro_hi=COALESCE(NULLIF(intro_hi,''),%s), "
                "background_en=COALESCE(NULLIF(background_en,''),COALESCE(background,%s)), background_hi=COALESCE(NULLIF(background_hi,''),%s), "
                "personality_en=COALESCE(NULLIF(personality_en,''),COALESCE(personality,%s)), personality_hi=COALESCE(NULLIF(personality_hi,''),%s), "
                "era_label=COALESCE(NULLIF(era_label,''),%s), silhouette_hint=COALESCE(NULLIF(silhouette_hint,''),%s), "
                "sources_json=COALESCE(NULLIF(sources_json,''),%s), uncertainty_note=COALESCE(NULLIF(uncertainty_note,''),%s), "
                "sort_order=CASE WHEN sort_order=0 THEN %s ELSE sort_order END WHERE id=%s",
                [pid, name_hi, title_hi, intro_en, intro_hi, bg_en, bg_hi, pers_en, pers_hi,
                 era_label, title_en, _j(sources), uncertainty, idx, row["id"]],
            )

    char_by_name = {r["name"]: r["id"] for r in dbm.qall("SELECT id, name FROM characters")}

    # Link related characters to places if empty
    place_char_links = {
        "Ayodhya": [char_by_name.get("Shri Ram"), char_by_name.get("Mata Sita")],
        "Lanka": [char_by_name.get("Mata Sita"), char_by_name.get("Shri Hanuman"), char_by_name.get("Shri Ram")],
        "Kurukshetra": [char_by_name.get("Shri Krishna"), char_by_name.get("Arjuna"), char_by_name.get("Bhishma")],
        "Hastinapur": [char_by_name.get("Bhishma"), char_by_name.get("Arjuna")],
        "Raigad Fort": [char_by_name.get("Chhatrapati Shivaji Maharaj"), char_by_name.get("Rajmata Jijabai"), char_by_name.get("Maharani Yesubai")],
        "Pratapgad Fort": [char_by_name.get("Chhatrapati Shivaji Maharaj")],
        "Sinhagad Fort": [char_by_name.get("Tanaji Malusare"), char_by_name.get("Chhatrapati Shivaji Maharaj")],
        "Purandar Fort": [char_by_name.get("Chhatrapati Sambhaji Maharaj"), char_by_name.get("Rajmata Jijabai")],
        "Sangameshwar": [char_by_name.get("Chhatrapati Sambhaji Maharaj"), char_by_name.get("Kavi Kalash")],
    }
    for pname, cids in place_char_links.items():
        pid = place_by_name.get(pname)
        clean_ids = ",".join(str(x) for x in cids if x)
        if pid and clean_ids:
            dbm.qexec("UPDATE places SET related_character_ids=COALESCE(NULLIF(related_character_ids,''),%s) WHERE id=%s", [clean_ids, pid])

    # 6. Stories + Ordered Chapters (Hindi + English)
    stories_seed = [
        {
            "slug": "ramayana",
            "period": "treta-yuga",
            "timeline_order": 1,
            "year_label": "Treta Yuga (Traditional)",
            "title": "Shri Ram and the Vanvaas",
            "title_hi": "श्री राम और वनवास यात्रा",
            "summary_en": "The promise that sent Shri Ram to the forest, the loss of Mata Sita, and the fall of Ravana.",
            "summary_hi": "पिता के वचन की रक्षा के लिए वनवास, माता सीता का हरण और लंका विजय की कथा।",
            "uncertainty": "Epic narrative rooted in the Valmiki Ramayana; historical chronology and certain geographical identifications (such as Lanka and Panchavati) are matters of literary and cultural tradition.",
            "sources": [
                {"label": "Valmiki Ramayana (Critical Edition, BORI / Baroda)", "url": "https://en.wikipedia.org/wiki/Ramayana"},
            ],
            "en_titles": [
                "Ayodhya and the Royal Promise",
                "Departure for the Forest",
                "Abduction at Panchavati & Jatayu's Courage",
                "Alliance with Sugriva & Hanuman's Leap",
                "Victory at Lanka & Return of Light",
            ],
            "hi_titles": [
                "अयोध्या और राजवचन",
                "वनवास के लिए प्रस्थान",
                "पंचवटी में हरण और जटायु का बलिदान",
                "सुग्रीव मैत्री और हनुमान जी की छलांग",
                "लंका विजय और दीपोत्सव वापसी",
            ],
            "en_chapters": [
                "In Ayodhya, King Dasharatha was ready to crown his eldest son, Shri Ram, as the next king. The whole city celebrated. Shri Ram was loved by everyone for his calm nature, his truthfulness and his respect for every person he met.\n\nBut Queen Kaikeyi remembered two boons the king had once promised her. She asked that her son Bharat be made king, and that Shri Ram be sent to the forest for fourteen years.",
                "Dasharatha was heartbroken, but a promise made by a king could not be broken. Shri Ram accepted the order with a smile. He said that obeying his father was his highest duty.\n\nMata Sita and Lakshman refused to stay behind. Together the three left Ayodhya and crossed the river into the forest, while the people of the city wept at the gates.",
                "For years they lived simply in the forests, near Panchavati. One day Ravana, the king of Lanka, came in disguise and carried Mata Sita away in his flying chariot. The great bird Jatayu tried to stop him and fought bravely, but he was wounded and fell.\n\nBefore he died, Jatayu told Shri Ram which way Ravana had gone.",
                "Shri Ram and Lakshman met Sugriva, the Vanar king, and became his friends. Sugriva sent his army in every direction to search for Mata Sita.\n\nShri Hanuman, son of the wind god, leaped across the sea to Lanka. He found Mata Sita in the Ashoka garden, gave her Shri Ram's ring as a sign, and returned with news that she was alive and waiting.",
                "The Vanar army built a bridge across the sea and reached Lanka. A great war followed. In the end Shri Ram defeated Ravana, and Mata Sita was freed.\n\nThe fourteen years were over. Shri Ram, Mata Sita and Lakshman returned to Ayodhya, where the citizens lit lamps along every road to welcome them home. This is remembered every year as Diwali, the festival of lights.",
            ],
            "hi_chapters": [
                "अयोध्या में महाराज दशरथ अपने ज्येष्ठ पुत्र श्री राम के राज्याभिषेक की तैयारी कर रहे थे। पूरा नगर उत्सव में डूबा था। श्री राम अपने शांत स्वभाव, सत्यनिष्ठा और सबके प्रति सम्मान के कारण अत्यंत प्रिय थे।\n\nतभी रानी कैकेयी ने राजा द्वारा पूर्व में दिए गए दो वरदान माँगे—भरत को राजगद्दी और श्री राम को चौदह वर्ष का वनवास।",
                "महाराज दशरथ अत्यंत दुःखी हुए, किंतु रघुकुल की मर्यादा में वचन अटल था। श्री राम ने पिता की आज्ञा को अपना सर्वोच्च धर्म मानकर मुस्कराते हुए वनवास स्वीकार किया।\n\nमाता सीता और लक्ष्मण भी साथ चल पड़े। नगरवासियों के अश्रुओं के बीच तीनों ने अयोध्या से वन की ओर प्रस्थान किया।",
                "कई वर्षों तक वे पंचवटी के वन में सादगी से रहे। एक दिन लंका के राजा रावण ने छल से माता सीता का हरण कर लिया। मार्ग में पक्षीराज जटायु ने माता सीता को बचाने के लिए वीरता से युद्ध किया और घायल हो गए।\n\nप्राण त्यागने से पूर्व जटायु ने श्री राम को रावण की दिशा का संकेत दिया।",
                "श्री राम और लक्ष्मण की भेंट वानरराज सुग्रीव से हुई। सुग्रीव ने माता सीता की खोज के लिए चारों दिशाओं में दल भेजे।\n\nपवनपुत्र श्री हनुमान ने महासागर लांघकर लंका में अशोक वाटिका में माता सीता को खोजा, उन्हें श्री राम की मुद्रिका दी और जीवित होने का संदेश लेकर लौटे।",
                "वानर सेना ने समुद्र पर सेतु निर्माण कर लंका पहुँचकर धर्मयुद्ध लड़ा। अंततः रावण पराजित हुआ और माता सीता मुक्त हुईं।\n\nचौदह वर्ष पूर्ण होने पर श्री राम, माता सीता और लक्ष्मण अयोध्या लौटे। नगरवासियों ने हर मार्ग पर दीप जलाकर स्वागत किया—जिसे आज भी दीपावली के रूप में मनाया जाता है।",
            ],
            "place_names": ["Ayodhya", "Ayodhya", "Lanka", "Lanka", "Ayodhya"],
            "date_labels": ["Ayodhya Kanda", "Forest Exile", "Aranya Kanda", "Sundara Kanda", "Yuddha Kanda"],
            "is_featured": 0,
        },
        {
            "slug": "mahabharata",
            "period": "dvapara-yuga",
            "timeline_order": 2,
            "year_label": "Dvapara Yuga (Traditional)",
            "title": "Shri Krishna and Arjuna at Kurukshetra",
            "title_hi": "कुरुक्षेत्र में श्री कृष्ण और अर्जुन",
            "summary_en": "How the war began, and the advice Shri Krishna gave on the field.",
            "summary_hi": "कुरुक्षेत्र युद्ध की पृष्ठभूमि और श्री कृष्ण द्वारा अर्जुन को दिया गया गीता उपदेश।",
            "uncertainty": "Epic narrative from the Mahabharata; while Hastinapur and Kurukshetra are real historical regions in North India, exact dating of the epic war varies widely across traditions and scholarship.",
            "sources": [
                {"label": "Mahabharata (BORI Critical Edition)", "url": "https://en.wikipedia.org/wiki/Mahabharata"},
                {"label": "Bhagavad Gita - Bhishma Parva", "url": "https://en.wikipedia.org/wiki/Bhagavad_Gita"},
            ],
            "en_titles": [
                "Rivalry at Hastinapur",
                "Exile and the Failed Peace Mission",
                "Arjuna's Doubt on the Battlefield",
                "The Wisdom of the Bhagavad Gita",
                "Eighteen Days and the Cost of War",
            ],
            "hi_titles": [
                "हस्तिनापुर में प्रतिद्वंद्विता",
                "वनवास और विफल शांति दूत",
                "रणभूमि में अर्जुन का विषाद",
                "श्रीमद्भगवद्गीता का उपदेश",
                "अठारह दिन का युद्ध और धर्म की सीख",
            ],
            "en_chapters": [
                "The Pandavas and the Kauravas were cousins from the royal house of Hastinapur. As they grew up, rivalry grew between them. Duryodhana, the eldest Kaurava, could not bear to share the kingdom.\n\nHe invited Yudhishthira to a game of dice. By unfair play, the Pandavas lost their kingdom, their wealth and their freedom.",
                "The Pandavas were sent to the forest for twelve years, and had to spend a thirteenth year in hiding. Draupadi, their wife, had been insulted in the royal court, and she never forgot it.\n\nWhen they returned, Duryodhana refused to give back even five villages. Shri Krishna himself went as a messenger to ask for peace, but the offer was rejected. War became certain.",
                "The two armies stood face to face on the plain of Kurukshetra. Arjuna, the great archer, asked Shri Krishna, his charioteer, to drive between the lines. When he saw teachers, uncles and cousins on the other side, his hands began to shake.\n\nHe put down his bow and said he could not fight.",
                "Shri Krishna spoke to him calmly. He told Arjuna to do his duty without being attached to the result, and that the soul is never destroyed. These words are recorded in the Bhagavad Gita.\n\nArjuna understood his confusion, picked up his bow, and was ready.",
                "The war lasted eighteen days. Bhishma, the grandsire, fell on a bed of arrows but waited to die at an auspicious time. Many great warriors, including Karna, were lost.\n\nThe Pandavas won, but at an enormous cost. Yudhishthira ruled with sorrow and wisdom, and the story is remembered as a lesson on dharma, duty and the price of war.",
            ],
            "hi_chapters": [
                "हस्तिनापुर के राजपरिवार में पांडव और कौरव चचेरे भाई थे। बड़े होने के साथ उनके बीच राज्य को लेकर प्रतिद्वंद्विता बढ़ती गई। दुर्योधन राज्य बाँटने के लिए तैयार नहीं था।\n\nउसने युधिष्ठिर को द्यूत क्रीड़ा के लिए आमंत्रित किया, जहाँ छल से पांडव अपना राज्य, संपत्ति और स्वतंत्रता हार गए।",
                "पांडवों को बारह वर्ष का वनवास और एक वर्ष का अज्ञातवास भुगतना पड़ा। राजसभा में हुए द्रौपदी के अपमान ने इस संघर्ष को और गहरा किया।\n\nलौटने पर भी दुर्योधन ने पाँच गाँव देने से इनकार कर दिया। स्वयं श्री कृष्ण शांति दूत बनकर गए, पर प्रस्ताव ठुकरा दिया गया और युद्ध अनिवार्य हो गया।",
                "कुरुक्षेत्र के मैदान में दोनों सेनाएँ आमने-सामने खड़ी थीं। महान धनुर्धर अर्जुन ने अपने सारथी श्री कृष्ण से रथ को दोनों सेनाओं के बीच ले जाने को कहा। सामने गुरुजनों और बंधु-बांधवों को देखकर उनका मन विचलित हो गया।\n\nउन्होंने गांडीव धनुष रख दिया और युद्ध करने से मना कर दिया।",
                "श्री कृष्ण ने शांत स्वर में अर्जुन को समझाया कि फल की आसक्ति छोड़कर अपना कर्तव्य करना ही सच्चा धर्म है, और आत्मा अविनाशी है। यही अमर संवाद श्रीमद्भगवद्गीता के रूप में प्रसिद्ध है।\n\nमोह दूर होने पर अर्जुन ने पुनः धनुष उठा लिया।",
                "यह युद्ध अठारह दिनों तक चला। पितामह भीष्म शरशय्या पर गिरे और अनेक महायोद्धा वीरगति को प्राप्त हुए।\n\nपांडव विजयी तो हुए, किंतु अपार जनहानि के साथ। युधिष्ठिर ने करुणा और विवेक से शासन किया—यह कथा धर्म, कर्तव्य और युद्ध की कीमत का शाश्वत संदेश देती है।",
            ],
            "place_names": ["Hastinapur", "Hastinapur", "Kurukshetra", "Kurukshetra", "Kurukshetra"],
            "date_labels": ["Sabha Parva", "Udyoga Parva", "Bhishma Parva", "Bhagavad Gita", "Shanti Parva"],
            "is_featured": 0,
        },
        {
            "slug": "shivaji-maharaj",
            "period": "swarajya-era",
            "timeline_order": 3,
            "year_label": "1630 – 1680 CE",
            "title": "Chhatrapati Shivaji Maharaj: The Making of Swarajya",
            "title_hi": "छत्रपति शिवाजी महाराज: स्वराज्य की स्थापना",
            "summary_en": "From the fort of Torna to the coronation at Raigad.",
            "summary_hi": "तोरणा दुर्ग से लेकर रायगढ़ राज्याभिषेक तक स्वराज्य निर्माण की गाथा।",
            "uncertainty": "Well-documented 17th-century history in contemporary Maratha (Jedhe Shakavali, Sabhasad Bakhar), Mughal, and European records.",
            "sources": [
                {"label": "Jadunath Sarkar - Shivaji and His Times", "url": "https://en.wikipedia.org/wiki/Shivaji"},
                {"label": "Sabhasad Bakhar (Krishnaji Anant Sabhasad, 1697)", "url": "https://en.wikipedia.org/wiki/Sabhasad_Bakhar"},
            ],
            "en_titles": [
                "Childhood at Shivneri & Sahyadri",
                "The Oath of Swarajya & Torna",
                "Battle of Pratapgad (1659)",
                "Agra Detention & Great Escape (1666)",
                "Coronation at Raigad (1674)",
            ],
            "hi_titles": [
                "शिवनेरी में जन्म और सह्याद्रि संस्कार",
                "स्वराज्य की शपथ और तोरणा विजय",
                "प्रतापगढ़ का संग्राम (1659)",
                "आगरा से साहसिक वापसी (1666)",
                "रायगढ़ में राज्याभिषेक (1674)",
            ],
            "en_chapters": [
                "Shivaji was born in 1630 at Shivneri fort, to Jijabai and Shahaji Bhosale. Jijabai raised him on stories of the Ramayana and Mahabharata, and taught him to value justice and the protection of the common people.\n\nAs a boy, he travelled the Sahyadri hills with his friends from the Mavala region, learning every path and every pass.",
                "In 1645, at a young age, Shivaji took an oath with his companions to establish Swarajya, a kingdom ruled by its own people. Soon afterwards he captured the fort of Torna, and then built Raigad nearby.\n\nHe understood that forts in the mountains, loyal soldiers and a fast navy would be the strength of his kingdom.",
                "In 1659 the Adilshahi general Afzal Khan marched against him with a huge army. A meeting was arranged at Pratapgad. Shivaji went prepared, because he did not trust the general.\n\nAt the meeting Afzal Khan attacked, and Shivaji killed him. His soldiers then defeated the leaderless army in the surrounding hills.",
                "In 1666 Shivaji went to Agra to meet the Mughal emperor Aurangzeb, but he was insulted in court and kept under watch. In August he escaped with his young son Sambhaji, and travelled hidden for weeks to reach home.\n\nThe escape became one of the most famous events in Indian history.",
                "On 6 June 1674, at Raigad, Shivaji was crowned with full rituals. Gaga Bhatt, a learned scholar from Varanasi, performed the ceremony. From that day he was Chhatrapati Shivaji Maharaj.\n\nHis rule was known for protecting farmers, respecting all religions and forming a well-organised administration. He passed away in 1680.",
            ],
            "hi_chapters": [
                "1630 ईस्वी में शिवनेरी दुर्ग में जिजाबाई और शाहजी भोसले के यहाँ शिवाजी का जन्म हुआ। माता जिजाबाई ने उन्हें रामायण और महाभारत की कथाओं से न्याय, सत्य और प्रजा रक्षा के संस्कार दिए।\n\nबाल्यकाल में उन्होंने मावल क्षेत्र के साथियों के साथ सह्याद्रि के हर दर्रे और मार्ग को भलीभांति समझा।",
                "1645 में युवावस्था में ही शिवाजी ने अपने साथियों के साथ स्वराज्य की स्थापना का संकल्प लिया। शीघ्र ही उन्होंने तोरणा दुर्ग जीता और रायगढ़ को सुदृढ़ बनाया।\n\nवे जानते थे कि पहाड़ी दुर्ग, निष्ठावान सैनिक और तेज नौसेना ही स्वराज्य की असली शक्ति होंगे।",
                "1659 में आदिलशाही सेनापति अफ़ज़ल खान विशाल सेना लेकर आया। प्रतापगढ़ की तलहटी में भेंट तय हुई। शिवाजी महाराज पूर्ण सतर्कता के साथ गए।\n\nभेंट के दौरान अफ़ज़ल खान के आक्रमण का उन्होंने निर्णायक उत्तर दिया और मराठा सेना ने शत्रु सेना को परास्त किया।",
                "1666 में वे अपने पुत्र संभाजी के साथ आगरा दरबार गए, जहाँ अपमान और कड़े पहरे में रखे जाने के बाद अगस्त 1666 में वे अद्भुत सूझबूझ से निकलकर सुरक्षित स्वराज्य लौट आए।\n\nयह घटना भारतीय इतिहास के सबसे साहसिक प्रसंगों में गिनी जाती है।",
                "6 जून 1674 को रायगढ़ दुर्ग में काशी के विद्वान गागाभट्ट द्वारा वैदिक विधि से उनका राज्याभिषेक हुआ और वे छत्रपति शिवाजी महाराज कहलाए।\n\nउनका शासन किसानों की रक्षा, सर्वधर्म सम्मान और सुव्यवस्थित अष्टप्रधान प्रशासन के लिए जाना जाता है। 1680 में उनका देहावसान हुआ।",
            ],
            "place_names": ["Raigad Fort", "Raigad Fort", "Pratapgad Fort", "Raigad Fort", "Raigad Fort"],
            "date_labels": ["1630 CE", "1645–1647 CE", "Nov 1659 CE", "Aug 1666 CE", "6 June 1674 CE"],
            "is_featured": 1,
        },
        {
            "slug": "sambhaji-maharaj",
            "period": "swarajya-era",
            "timeline_order": 4,
            "year_label": "1657 – 1689 CE",
            "title": "Chhatrapati Sambhaji Maharaj: Guardian of Swarajya",
            "title_hi": "छत्रपति संभाजी महाराज: स्वराज्य के रक्षक",
            "summary_en": "The scholar and warrior who kept Swarajya alive against the Mughal empire.",
            "summary_hi": "विद्वान और अजेय योद्धा जिन्होंने मुगल साम्राज्य के विरुद्ध स्वराज्य की रक्षा की।",
            "uncertainty": "Documented 17th-century history recorded in Maratha chronologies, Mughal court chronicles (Maasir-i-Alamgiri), and European East India Company letters.",
            "sources": [
                {"label": "Kamal Gokhale - Chhatrapati Sambhaji", "url": "https://en.wikipedia.org/wiki/Sambhaji"},
                {"label": "Setumadhavrao Pagdi - Studies in Maratha History", "url": "https://en.wikipedia.org/wiki/Sambhaji#Reign"},
            ],
            "en_titles": [
                "Birth at Purandar & Early Education",
                "Scholar of Budhbhushanam",
                "Coronation at Raigad (1681)",
                "Eight-Year Defense Against the Mughals",
                "Capture at Sangameshwar & Legacy (1689)",
            ],
            "hi_titles": [
                "पुरंदर में जन्म और शिक्षा",
                "'बुधभूषणम्' के विद्वान रचयिता",
                "रायगढ़ में राज्याभिषेक (1681)",
                "मुगल आक्रमण के विरुद्ध आठ वर्षों का संघर्ष",
                "संगमेश्वर बलिदान और स्वराज्य की अमरता (1689)",
            ],
            "en_chapters": [
                "Sambhaji was born on 14 May 1657 at Purandar fort. His mother, Saibai, passed away when he was a child, and his grandmother Jijabai raised him.\n\nHe studied Sanskrit and several other languages, and also trained in horse riding and weapons from a young age.",
                "Sambhaji was a scholar as well as a warrior. He wrote a Sanskrit work called Budhbhushanam, which deals with the duties of a king.\n\nHe stayed close to his father in his early years and learned the work of government, forts and diplomacy.",
                "After Chhatrapati Shivaji Maharaj passed away in 1680, there was a struggle about who should succeed him. Sambhaji took charge, and was formally crowned at Raigad in January 1681.\n\nHe had to guard the kingdom not only from enemies outside, but also from conspiracies within.",
                "In 1681 the Mughal emperor Aurangzeb came to the Deccan with a very large army, determined to finish Swarajya. Sambhaji fought him for years. He also took action against the Portuguese and against the Siddi of Janjira.\n\nHe kept the Mughal army busy in a long, tiring war.",
                "In February 1689, Sambhaji and his adviser Kavi Kalash were captured near Sangameshwar. Both were executed in March 1689.\n\nIt is remembered as a tragic moment, but Swarajya did not end. His brother Rajaram and then Maharani Tarabai carried on the fight, and the Marathas finally outlasted the Mughal campaign.",
            ],
            "hi_chapters": [
                "14 मई 1657 को पुरंदर दुर्ग में संभाजी का जन्म हुआ। बाल्यावस्था में माता सईबाई के निधन के बाद दादी राजमाता जिजाबाई ने उनका पालन-पोषण किया।\n\nउन्होंने कम उम्र में ही संस्कृत व अन्य भाषाओं के साथ घुड़सवारी और शस्त्र विद्या में निपुणता प्राप्त की।",
                "संभाजी केवल योद्धा ही नहीं बल्कि प्रखर विद्वान भी थे। उन्होंने राजधर्म और नीति पर 'बुधभूषणम्' नामक संस्कृत ग्रंथ की रचना की।\n\nकिशोरावस्था में ही उन्होंने पिता के साथ शासन, दुर्ग प्रबंधन और कूटनीति का प्रत्यक्ष अनुभव पाया।",
                "1680 में छत्रपति शिवाजी महाराज के निधन के पश्चात उत्तराधिकार के कठिन दौर में संभाजी ने नेतृत्व संभाला और जनवरी 1681 में रायगढ़ में विधिवत राज्याभिषेक हुआ।\n\nउन्हें बाहरी शत्रुओं के साथ-साथ आंतरिक षड्यंत्रों से भी स्वराज्य की रक्षा करनी पड़ी।",
                "1681 में औरंगज़ेब विशाल सेना लेकर दक्कन में स्वराज्य को समाप्त करने उतरा। संभाजी महाराज ने वर्षों तक मुगलों, पुर्तगालियों और जंजीरा के सिद्दी के विरुद्ध मोर्चा संभाले रखा।\n\nउन्होंने मुगल अभियान को लंबे और थका देने वाले युद्ध में उलझाए रखा।",
                "फरवरी 1689 में संगमेश्वर के निकट संभाजी महाराज और उनके मंत्री कवि कलश को बंदी बनाया गया और मार्च 1689 में उन्होंने प्राण त्याग दिए पर स्वाभिमान नहीं छोड़ा।\n\nउनके बाद राजाराम महाराज और महारानी ताराबाई ने स्वराज्य का संघर्ष जारी रखा और अंततः मराठा शक्ति विजयी रही।",
            ],
            "place_names": ["Purandar Fort", "Purandar Fort", "Raigad Fort", "Purandar Fort", "Sangameshwar"],
            "date_labels": ["14 May 1657 CE", "1670s CE", "Jan 1681 CE", "1681–1688 CE", "Feb–Mar 1689 CE"],
            "is_featured": 0,
        },
    ]

    story_by_title = {}
    for st in stories_seed:
        cid = cat_by_slug.get(st["slug"])
        pid = period_by_slug.get(st["period"])
        row = dbm.qone("SELECT id, content FROM stories WHERE title=%s", [st["title"]])
        joined_en = "\n---\n".join(st["en_chapters"])
        joined_hi = "\n---\n".join(st["hi_chapters"])
        if not row:
            sid = dbm.qexec(
                "INSERT INTO stories (category_id,title,summary,content,heading,title_hi,summary_en,summary_hi,content_hi,"
                "period_id,timeline_order,year_label,sources_json,uncertainty_note,is_featured,is_published) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [cid, st["title"], st["summary_en"], joined_en, st["title"], st["title_hi"], st["summary_en"], st["summary_hi"],
                 joined_hi, pid, st["timeline_order"], st["year_label"], _j(st["sources"]), st["uncertainty"], st["is_featured"]],
            )
        else:
            sid = row["id"]
            dbm.qexec(
                "UPDATE stories SET heading=COALESCE(NULLIF(heading,''),title), title_hi=COALESCE(NULLIF(title_hi,''),%s), "
                "summary_en=COALESCE(NULLIF(summary_en,''),COALESCE(summary,%s)), summary_hi=COALESCE(NULLIF(summary_hi,''),%s), "
                "content_hi=COALESCE(NULLIF(content_hi,''),%s), period_id=COALESCE(period_id,%s), "
                "timeline_order=CASE WHEN timeline_order=0 THEN %s ELSE timeline_order END, "
                "year_label=COALESCE(NULLIF(year_label,''),%s), sources_json=COALESCE(NULLIF(sources_json,''),%s), "
                "uncertainty_note=COALESCE(NULLIF(uncertainty_note,''),%s), "
                "is_featured=CASE WHEN is_featured=0 THEN %s ELSE is_featured END WHERE id=%s",
                [st["title_hi"], st["summary_en"], st["summary_hi"], joined_hi, pid,
                 st["timeline_order"], st["year_label"], _j(st["sources"]), st["uncertainty"], st["is_featured"], sid],
            )
        story_by_title[st["title"]] = sid

        # Seed story_chapters if none exist yet for this story
        existing_ch = dbm.qval("SELECT COUNT(*) FROM story_chapters WHERE story_id=%s", [sid])
        if not existing_ch:
            for c_idx in range(len(st["en_chapters"])):
                pname = st["place_names"][c_idx]
                dbm.qexec(
                    "INSERT INTO story_chapters (story_id,chapter_order,title_en,title_hi,content_en,content_hi,event_date_label,place_id) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    [sid, c_idx + 1, st["en_titles"][c_idx], st["hi_titles"][c_idx],
                     st["en_chapters"][c_idx], st["hi_chapters"][c_idx], st["date_labels"][c_idx], place_by_name.get(pname)],
                )

    # Also ensure any other existing story without chapters gets chapter records from split_scenes
    for srow in dbm.qall("SELECT id, content FROM stories"):
        if not dbm.qval("SELECT COUNT(*) FROM story_chapters WHERE story_id=%s", [srow["id"]]):
            for ch in _chapters_from_story_content(srow.get("content") or ""):
                dbm.qexec(
                    "INSERT INTO story_chapters (story_id,chapter_order,title_en,title_hi,content_en,content_hi) VALUES (%s,%s,%s,%s,%s,%s)",
                    [srow["id"], ch["chapter_order"], ch["title_en"], ch["title_hi"], ch["content_en"], ch["content_hi"]],
                )

    # Link related stories to places
    place_story_links = {
        "Ayodhya": [story_by_title.get("Shri Ram and the Vanvaas")],
        "Lanka": [story_by_title.get("Shri Ram and the Vanvaas")],
        "Kurukshetra": [story_by_title.get("Shri Krishna and Arjuna at Kurukshetra")],
        "Hastinapur": [story_by_title.get("Shri Krishna and Arjuna at Kurukshetra")],
        "Raigad Fort": [story_by_title.get("Chhatrapati Shivaji Maharaj: The Making of Swarajya"), story_by_title.get("Chhatrapati Sambhaji Maharaj: Guardian of Swarajya")],
        "Pratapgad Fort": [story_by_title.get("Chhatrapati Shivaji Maharaj: The Making of Swarajya")],
        "Sinhagad Fort": [story_by_title.get("Chhatrapati Shivaji Maharaj: The Making of Swarajya")],
        "Purandar Fort": [story_by_title.get("Chhatrapati Sambhaji Maharaj: Guardian of Swarajya")],
        "Sangameshwar": [story_by_title.get("Chhatrapati Sambhaji Maharaj: Guardian of Swarajya")],
    }
    for pname, sids in place_story_links.items():
        pid = place_by_name.get(pname)
        clean_ids = ",".join(str(x) for x in sids if x)
        if pid and clean_ids:
            dbm.qexec("UPDATE places SET related_story_ids=COALESCE(NULLIF(related_story_ids,''),%s) WHERE id=%s", [clean_ids, pid])

    # 7. Quiz questions (only if quiz table empty)
    if not dbm.qval("SELECT COUNT(*) FROM quiz"):
        quiz_seed = [
            ("ramayana", "Who was the father of Shri Ram?", "Dasharatha", "Janaka", "Ravana", "Sugriva", "a", "श्री राम के पिता कौन थे?", "King Dasharatha of Ayodhya was Shri Ram's father."),
            ("ramayana", "Which bird fought Ravana to save Mata Sita?", "Garuda", "Jatayu", "Sampati", "Hamsa", "b", "माता सीता की रक्षा के लिए रावण से किस पक्षी ने युद्ध किया?", "Jatayu bravely confronted Ravana and informed Shri Ram."),
            ("ramayana", "Who crossed the sea to Lanka to find Mata Sita?", "Angada", "Sugriva", "Shri Hanuman", "Nala", "c", "समुद्र लांघकर लंका में माता सीता को किसने खोजा?", "Shri Hanuman leaped across the sea to Ashoka Vatika."),
            ("mahabharata", "Who spoke the Bhagavad Gita to Arjuna?", "Shri Krishna", "Bhishma", "Drona", "Vidura", "a", "अर्जुन को भगवद्गीता का उपदेश किसने दिया?", "Shri Krishna spoke the Bhagavad Gita to Arjuna at Kurukshetra."),
            ("mahabharata", "On which battlefield was the Mahabharata war fought?", "Panipat", "Kurukshetra", "Ayodhya", "Raigad", "b", "महाभारत का युद्ध किस रणभूमि में लड़ा गया?", "The war took place on the plain of Kurukshetra in Haryana."),
            ("mahabharata", "Who lay on a bed of arrows?", "Karna", "Duryodhana", "Arjuna", "Bhishma", "d", "शरशय्या पर कौन लेटे थे?", "Grandsire Bhishma lay on a bed of arrows until Uttarayana."),
            ("shivaji-maharaj", "Where was Shivaji Maharaj crowned in 1674?", "Raigad", "Pratapgad", "Sinhagad", "Torna", "a", "1674 में शिवाजी महाराज का राज्याभिषेक कहाँ हुआ?", "He was crowned Chhatrapati on 6 June 1674 at Raigad Fort."),
            ("shivaji-maharaj", "Which general was killed at Pratapgad in 1659?", "Shaista Khan", "Afzal Khan", "Jai Singh", "Diler Khan", "b", "1659 में प्रतापगढ़ में कौन सा सेनापति मारा गया?", "Adilshahi general Afzal Khan was defeated at Pratapgad in Nov 1659."),
            ("shivaji-maharaj", "In which year was the coronation of Shivaji Maharaj?", "1659", "1666", "1674", "1680", "c", "शिवाजी महाराज का राज्याभिषेक किस वर्ष हुआ?", "The coronation took place on 6 June 1674."),
            ("sambhaji-maharaj", "At which fort was Sambhaji Maharaj born?", "Raigad", "Purandar", "Pratapgad", "Panhala", "b", "संभाजी महाराज का जन्म किस दुर्ग पर हुआ?", "Chhatrapati Sambhaji Maharaj was born at Purandar Fort on 14 May 1657."),
            ("sambhaji-maharaj", "Which Sanskrit work did Sambhaji Maharaj write?", "Budhbhushanam", "Arthashastra", "Raghuvamsha", "Meghaduta", "a", "संभाजी महाराज ने किस संस्कृत ग्रंथ की रचना की?", "Budhbhushanam is a Sanskrit treatise on statecraft and royal duties."),
            ("sambhaji-maharaj", "In which year was Sambhaji Maharaj formally crowned?", "1674", "1680", "1681", "1689", "c", "संभाजी महाराज का विधिवत राज्याभिषेक किस वर्ष हुआ?", "He was formally crowned at Raigad in January 1681."),
        ]
        for cslug, q, a, b, c, d, ans, qhi, exp in quiz_seed:
            dbm.qexec(
                "INSERT INTO quiz (category_id,question,a,b,c,d,answer,question_hi,explanation_en,is_published) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [cat_by_slug.get(cslug), q, a, b, c, d, ans, qhi, exp],
            )

    # 8. Journeys & Stops
    if not dbm.qval("SELECT COUNT(*) FROM journeys"):
        j1 = dbm.qexec(
            "INSERT INTO journeys (title_en,title_hi,slug,category_id,period_id,story_id,description_en,description_hi,uncertainty_note,sources_json,is_published,sort_order) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,1)",
            [
                "Ramayana Traditional Route: Ayodhya to Lanka",
                "रामायण परंपरागत मार्ग: अयोध्या से लंका",
                "ramayana-route",
                cat_by_slug.get("ramayana"),
                period_by_slug.get("treta-yuga"),
                story_by_title.get("Shri Ram and the Vanvaas"),
                "Follow the narrative journey from Kosala's capital Ayodhya to Lanka as recounted in the Valmiki Ramayana.",
                "वाल्मीकि रामायण के अनुसार अयोध्या से लंका तक की कथात्मक यात्रा।",
                "Traditional & literary pilgrimage route; intermediate stops and exact epic locations vary across regional traditions.",
                _j([{"label": "Valmiki Ramayana Geography Notes", "url": "https://en.wikipedia.org/wiki/Ramayana"}]),
            ],
        )
        for order, pname, ten, thi, nen, nhi, unc in [
            (1, "Ayodhya", "Ayodhya: Departure for Vanvaas", "अयोध्या: वनवास प्रस्थान", "Shri Ram, Mata Sita, and Lakshman depart from Kosala's capital.", "श्री राम, माता सीता और लक्ष्मण का अयोध्या से प्रस्थान।", 0),
            (2, "Lanka", "Lanka: Ashoka Vatika & Victory", "लंका: अशोक वाटिका और विजय", "Shri Hanuman reaches Lanka and Shri Ram defeats Ravana.", "हनुमान जी का लंका पहुँचना और धर्मयुद्ध में विजय।", 1),
        ]:
            if place_by_name.get(pname):
                dbm.qexec(
                    "INSERT INTO journey_stops (journey_id,stop_order,place_id,title_en,title_hi,notes_en,notes_hi,is_uncertain) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    [j1, order, place_by_name[pname], ten, thi, nen, nhi, unc],
                )

        j2 = dbm.qexec(
            "INSERT INTO journeys (title_en,title_hi,slug,category_id,period_id,story_id,description_en,description_hi,uncertainty_note,sources_json,is_published,sort_order) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,2)",
            [
                "Swarajya Sahyadri Forts & Campaigns (1657–1689)",
                "स्वराज्य के सह्याद्रि दुर्ग और अभियान (1657–1689)",
                "swarajya-forts",
                cat_by_slug.get("shivaji-maharaj"),
                period_by_slug.get("swarajya-era"),
                story_by_title.get("Chhatrapati Shivaji Maharaj: The Making of Swarajya"),
                "Trace the documented mountain forts that formed the backbone of Maratha Swarajya across Maharashtra.",
                "महाराष्ट्र के उन ऐतिहासिक पर्वतीय दुर्गों का क्रम जो मराठा स्वराज्य की रीढ़ बने।",
                "Fort locations and campaign years are well-documented in historical chronicles and ASI records.",
                _j([{"label": "Jadunath Sarkar - Shivaji and His Times", "url": "https://en.wikipedia.org/wiki/Maratha_Empire"}]),
            ],
        )
        for order, pname, ten, thi, nen, nhi in [
            (1, "Pratapgad Fort", "Pratapgad (1656–1659)", "प्रतापगढ़ (1656–1659)", "Site of the decisive 1659 victory over Afzal Khan.", "1659 में अफ़ज़ल खान पर निर्णायक विजय का स्थल।"),
            (2, "Purandar Fort", "Purandar (1657 & 1665)", "पुरंदर (1657 व 1665)", "Birthplace of Chhatrapati Sambhaji Maharaj and site of the 1665 defense.", "संभाजी महाराज की जन्मस्थली और 1665 का प्रसिद्ध संघर्ष।"),
            (3, "Sinhagad Fort", "Sinhagad (1670)", "सिंहगढ़ (1670)", "Recaptured by Subhedar Tanaji Malusare in February 1670.", "फरवरी 1670 में तानाजी मालुसरे द्वारा विजित दुर्ग।"),
            (4, "Raigad Fort", "Raigad Capital (1674)", "रायगढ़ राजधानी (1674)", "Royal capital where Shivaji Maharaj (1674) and Sambhaji Maharaj (1681) were crowned.", "स्वराज्य की राजधानी जहाँ दोनों छत्रपतियों का राज्याभिषेक हुआ।"),
            (5, "Sangameshwar", "Sangameshwar (1689)", "संगमेश्वर (1689)", "Where Chhatrapati Sambhaji Maharaj was captured in February 1689.", "फरवरी 1689 में संभाजी महाराज की गिरफ्तारी का स्थान।"),
        ]:
            if place_by_name.get(pname):
                dbm.qexec(
                    "INSERT INTO journey_stops (journey_id,stop_order,place_id,title_en,title_hi,notes_en,notes_hi,is_uncertain) VALUES (%s,%s,%s,%s,%s,%s,%s,0)",
                    [j2, order, place_by_name[pname], ten, thi, nen, nhi],
                )

    # 9. Timeline events
    if not dbm.qval("SELECT COUNT(*) FROM timeline_events"):
        tl_seed = [
            ("treta-yuga", "ramayana", 1, "Traditional Era", "Shri Ram accepts Vanvaas", "श्री राम द्वारा वनवास स्वीकार", "event",
             "Upholding royal dharma and father's promise, Shri Ram leaves Ayodhya with Mata Sita and Lakshman.",
             "राजधर्म और पिता के वचन के पालन हेतु श्री राम का वन गमन।",
             "Shri Ram and the Vanvaas", "Shri Ram", "Ayodhya", 1, "Epic chronology (Treta Yuga); non-datable by contemporary inscriptions."),
            ("dvapara-yuga", "mahabharata", 2, "Traditional Era", "Discourse of the Bhagavad Gita", "श्रीमद्भगवद्गीता का उपदेश", "event",
             "At Kurukshetra, Shri Krishna counsels Arjuna on selfless action (Nishkama Karma) and duty.",
             "कुरुक्षेत्र की रणभूमि में श्री कृष्ण द्वारा अर्जुन को निष्काम कर्म का उपदेश।",
             "Shri Krishna and Arjuna at Kurukshetra", "Shri Krishna", "Kurukshetra", 1, "Epic chronology; archaeological PGW culture at Kurukshetra/Hastinapur dates c. 1200–600 BCE."),
            ("swarajya-era", "shivaji-maharaj", 3, "1630 CE", "Birth of Shivaji Maharaj at Shivneri", "शिवनेरी दुर्ग पर शिवाजी महाराज का जन्म", "ruler",
             "Born to Shahaji Raje and Rajmata Jijabai; raised with ideals of justice and Swarajya.",
             "शाहजी राजे और राजमाता जिजाबाई के यहाँ जन्म तथा स्वराज्य के संस्कार।",
             "Chhatrapati Shivaji Maharaj: The Making of Swarajya", "Chhatrapati Shivaji Maharaj", "Raigad Fort", 0, ""),
            ("swarajya-era", "shivaji-maharaj", 4, "Nov 1659 CE", "Victory at Pratapgad", "प्रतापगढ़ विजय", "battle",
             "Shivaji Maharaj defeats Adilshahi general Afzal Khan in the Sahyadri hills.",
             "प्रतापगढ़ में अफ़ज़ल खान की विशाल सेना पर निर्णायक विजय।",
             "Chhatrapati Shivaji Maharaj: The Making of Swarajya", "Chhatrapati Shivaji Maharaj", "Pratapgad Fort", 0, ""),
            ("swarajya-era", "shivaji-maharaj", 5, "Feb 1670 CE", "Capture of Sinhagad (Kondhana)", "सिंहगढ़ (कोंढाणा) विजय", "battle",
             "Subhedar Tanaji Malusare leads a midnight escalade to win Kondhana for Swarajya.",
             "सूबेदार तानाजी मालुसरे के नेतृत्व में कोंढाणा दुर्ग की रात्रि विजय।",
             "Chhatrapati Shivaji Maharaj: The Making of Swarajya", "Tanaji Malusare", "Sinhagad Fort", 0, ""),
            ("swarajya-era", "shivaji-maharaj", 6, "6 June 1674 CE", "Coronation of Chhatrapati Shivaji Maharaj", "छत्रपति शिवाजी महाराज का राज्याभिषेक", "ruler",
             "Crowned Chhatrapati at Raigad Fort with Ashtapradhan governance and royal coinage (Shivrai).",
             "रायगढ़ दुर्ग में वैदिक विधि से राज्याभिषेक और अष्टप्रधान मंडल की स्थापना।",
             "Chhatrapati Shivaji Maharaj: The Making of Swarajya", "Chhatrapati Shivaji Maharaj", "Raigad Fort", 0, ""),
            ("swarajya-era", "sambhaji-maharaj", 7, "Jan 1681 CE", "Coronation of Chhatrapati Sambhaji Maharaj", "छत्रपति संभाजी महाराज का राज्याभिषेक", "ruler",
             "Second Chhatrapati ascends the throne at Raigad and begins an eight-year defense of Swarajya.",
             "रायगढ़ में राज्याभिषेक और मुगल साम्राज्य के विरुद्ध आठ वर्षों का अडिग संघर्ष।",
             "Chhatrapati Sambhaji Maharaj: Guardian of Swarajya", "Chhatrapati Sambhaji Maharaj", "Raigad Fort", 0, ""),
            ("swarajya-era", "sambhaji-maharaj", 8, "Feb–Mar 1689 CE", "Martyrdom at Sangameshwar & Tulapur", "संगमेश्वर और तुलापुर में बलिदान", "event",
             "Captured at Sangameshwar with Kavi Kalash, Sambhaji Maharaj refused submission and inspired continuing Maratha resistance.",
             "संगमेश्वर में बंदी बनाए जाने के बाद भी स्वाभिमान की रक्षा करते हुए सर्वोच्च बलिदान।",
             "Chhatrapati Sambhaji Maharaj: Guardian of Swarajya", "Chhatrapati Sambhaji Maharaj", "Sangameshwar", 0, ""),
        ]
        for pslug, cslug, order, yr, ten, thi, etype, sen, shi, stitle, cname, pname, unc, unote in tl_seed:
            dbm.qexec(
                "INSERT INTO timeline_events (period_id,category_id,event_order,year_label,title_en,title_hi,event_type,"
                "summary_en,summary_hi,story_id,character_id,place_id,is_uncertain,uncertainty_note,is_published) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [period_by_slug.get(pslug), cat_by_slug.get(cslug), order, yr, ten, thi, etype, sen, shi,
                 story_by_title.get(stitle), char_by_name.get(cname), place_by_name.get(pname), unc, unote],
            )

    # 10. Monument clickable architectural parts
    if not dbm.qval("SELECT COUNT(*) FROM monument_parts"):
        mp_seed = [
            ("Raigad Fort", "Maha Darwaja (Main Gate)", "महा दरवाज़ा (मुख्य प्रवेश द्वार)", 28, 66,
             "Massive fortified stone gateway guarded by twin bastions built into the cliffside.",
             "चट्टान में निर्मित दो विशाल बुर्जों से सुरक्षित मुख्य प्रवेश द्वार।", "17th century CE"),
            ("Raigad Fort", "Rajbhavan & Coronation Courtyard", "राजभवन एवं राज्याभिषेक प्रांगण", 52, 42,
             "Central palace complex and ceremonial courtyard where Shivaji Maharaj was crowned in 1674.",
             "मुख्य राजप्रासाद परिसर जहाँ 1674 में छत्रपति शिवाजी महाराज का राज्याभिषेक हुआ।", "1674 CE"),
            ("Raigad Fort", "Jagdishwar Temple & Samadhi", "जगदीश्वर मंदिर एवं समाधि", 72, 34,
             "Shiva temple complex and the memorial samadhi of Chhatrapati Shivaji Maharaj.",
             "भगवान जगदीश्वर का मंदिर और छत्रपति शिवाजी महाराज की समाधि।", "Late 17th century CE"),
            ("Raigad Fort", "Takmak Tok (Cliff Watchpoint)", "टकमक टोक", 16, 48,
             "Steep western cliff overlooking the valleys, used as a lookout and execution precipice.",
             "पश्चिमी खड़ी चट्टान जहाँ से चारों ओर की घाटियों पर निगरानी रखी जाती थी।", "17th century CE"),
            ("Pratapgad Fort", "Bhavani Mata Temple", "माता भवानी मंदिर", 46, 38,
             "Historic temple inside the upper fort dedicated to Goddess Tulja Bhavani.",
             "ऊपरी दुर्ग में स्थित माता तुलजा भवानी का ऐतिहासिक मंदिर।", "1661 CE"),
            ("Pratapgad Fort", "Afzal Burj (Bastion)", "अफ़ज़ल बुर्ज", 70, 58,
             "Bastion overlooking the foothills where the 1659 encounter took place.",
             "वह बुर्ज जहाँ से 1659 के ऐतिहासिक संग्राम क्षेत्र की निगरानी की जाती थी।", "17th century CE"),
        ]
        for idx, (pname, en, hi, x, y, den, dhi, pnote) in enumerate(mp_seed, start=1):
            pid = place_by_name.get(pname)
            if pid:
                dbm.qexec(
                    "INSERT INTO monument_parts (place_id,part_name_en,part_name_hi,x_pct,y_pct,description_en,description_hi,period_note,sort_order) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    [pid, en, hi, x, y, den, dhi, pnote, idx],
                )

    # 11. Artifacts (3D-style reveal)
    if not dbm.qval("SELECT COUNT(*) FROM artifacts"):
        art_seed = [
            ("Shivrai Copper & Gold Hon Coinage", "शिवराई एवं होन मुद्रा", "coin", "swarajya-era", "shivaji-maharaj", "Raigad Fort",
             "Chhatrapati Shivaji Maharaj", "Copper (Shivrai) / Gold (Hon)", "c. 1674–1818 CE",
             "Issued at the 1674 coronation bearing Devanagari inscriptions 'Shri Raja Shiva' and 'Chhatrapati', marking sovereign Maratha coinage.",
             "1674 के राज्याभिषेक के समय प्रचलित मुद्रा जिस पर देवनागरी में 'श्री राजा शिव' तथा 'छत्रपति' अंकित था।",
             "coin", "Reserve Bank of India Monetary Museum / CSMVS Mumbai", "https://en.wikipedia.org/wiki/Shivrai",
             "Metadata based on published numismatic museum records; visual shown as interactive 3D emblem.", 0, ""),
            ("Rajmudra (Royal Seal of Swarajya)", "स्वराज्य की राजमुद्रा", "seal", "swarajya-era", "shivaji-maharaj", "Raigad Fort",
             "Chhatrapati Shivaji Maharaj", "Carved Metal Seal", "c. 1645–1680 CE",
             "Octagonal Sanskrit seal used on official orders of Shivaji Maharaj, proclaiming that Swarajya grows like the crescent moon for the welfare of all.",
             "अष्टकोणीय संस्कृत राजमुद्रा जो प्रतिपदा के चंद्रमा की भाँति लोककल्याण हेतु स्वराज्य की वृद्धि का उद्घोष करती है।",
             "seal", "Bharat Itihas Sanshodhak Mandal, Pune", "https://en.wikipedia.org/wiki/Rajmudra",
             "Historical seal text preserved in 17th-century archival letters.", 0, ""),
            ("Maratha Firangi & Dandpatta Sword Tradition", "मराठा फिरंगी एवं दंडपट्टा", "sword", "swarajya-era", "shivaji-maharaj", "Pratapgad Fort",
             "Tanaji Malusare", "Forged Steel & Hilt Guard", "17th–18th century CE",
             "Gauntlet sword (Dandpatta) and straight-bladed Firangi widely used by Maratha cavalry and hill infantry in Sahyadri warfare.",
             "सह्याद्रि के दुर्गम युद्धों और मराठा घुड़सवार सेना में प्रयुक्त दंडपट्टा तथा सीधी तलवार की ऐतिहासिक परंपरा।",
             "sword", "Chhatrapati Shivaji Maharaj Vastu Sangrahalaya / Satara Museum", "https://en.wikipedia.org/wiki/Pata_(sword)",
             "Museum collection typology; individual attributed blades are often debated by historians.", 1,
             "While Maratha sword types are well preserved in museums, attributing a specific surviving blade to an individual hero is often uncertain."),
            ("Painted Grey Ware (PGW) Archaeological Pottery", "चित्रित धूसर मृदभांड (PGW)", "sculpture", "dvapara-yuga", "mahabharata", "Hastinapur",
             "Bhishma", "Fine Grey Terracotta", "c. 1200–600 BCE",
             "Distinctive Iron Age fine grey pottery excavated at Hastinapur, Kurukshetra, and Indraprastha regions in the Ganga-Yamuna Doab.",
             "हस्तिनापुर और कुरुक्षेत्र क्षेत्र के उत्खनन में प्राप्त लौह युगीन चित्रित धूसर मृदभांड।",
             "sculpture", "Archaeological Survey of India (ASI) Excavations", "https://en.wikipedia.org/wiki/Painted_Grey_Ware_culture",
             "Archaeological culture data from ASI reports.", 1,
             "Scholars debate the exact relationship between PGW archaeological layers and Mahabharata textual narratives."),
        ]
        for idx, (ten, thi, atype, pslug, cslug, pname, cname, mat, dating, den, dhi, mstyle, mus, surl, lnote, unc, unote) in enumerate(art_seed, start=1):
            dbm.qexec(
                "INSERT INTO artifacts (title_en,title_hi,artifact_type,period_id,category_id,place_id,character_id,material,dating_label,"
                "description_en,description_hi,model_style,museum_or_archive,source_url,license_note,is_uncertain,uncertainty_note,is_published,sort_order) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s)",
                [ten, thi, atype, period_by_slug.get(pslug), cat_by_slug.get(cslug), place_by_name.get(pname), char_by_name.get(cname),
                 mat, dating, den, dhi, mstyle, mus, surl, lnote, unc, unote, idx],
            )

    # 12. Dynasty Tree Nodes
    if not dbm.qval("SELECT COUNT(*) FROM dynasty_nodes"):
        n_jija = dbm.qexec(
            "INSERT INTO dynasty_nodes (tree_group,name_en,name_hi,title_en,title_hi,reign_label,parent_id,character_id,category_id,period_id,bio_en,bio_hi,sort_order,is_published) "
            "VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,1,1)",
            ["Swarajya (Bhosale)", "Shahaji Raje & Rajmata Jijabai", "शाहजी राजे एवं राजमाता जिजाबाई",
             "Foundational Parents of Swarajya", "स्वराज्य के प्रेरणास्रोत माता-पिता", "c. 1594–1674 CE",
             char_by_name.get("Rajmata Jijabai"), cat_by_slug.get("shivaji-maharaj"), period_by_slug.get("swarajya-era"),
             "Laid the political, Jagir, and moral foundation in Pune for Swarajya.", "पुणे जागीर में स्वराज्य की नैतिक और राजनीतिक नींव रखी।"],
        )
        n_shiv = dbm.qexec(
            "INSERT INTO dynasty_nodes (tree_group,name_en,name_hi,title_en,title_hi,reign_label,parent_id,character_id,category_id,period_id,bio_en,bio_hi,sort_order,is_published) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,2,1)",
            ["Swarajya (Bhosale)", "Chhatrapati Shivaji Maharaj", "छत्रपति शिवाजी महाराज",
             "Founder & First Chhatrapati", "स्वराज्य संस्थापक व प्रथम छत्रपति", "1630–1680 CE (Crowned 1674)",
             n_jija, char_by_name.get("Chhatrapati Shivaji Maharaj"), cat_by_slug.get("shivaji-maharaj"), period_by_slug.get("swarajya-era"),
             "Established sovereign Maratha state centered on Sahyadri forts and Ashtapradhan governance.", "सह्याद्रि दुर्गों और अष्टप्रधान प्रशासन पर आधारित स्वतंत्र स्वराज्य स्थापित किया।"],
        )
        dbm.qexec(
            "INSERT INTO dynasty_nodes (tree_group,name_en,name_hi,title_en,title_hi,reign_label,parent_id,character_id,category_id,period_id,bio_en,bio_hi,sort_order,is_published) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,3,1)",
            ["Swarajya (Bhosale)", "Chhatrapati Sambhaji Maharaj", "छत्रपति संभाजी महाराज",
             "Second Chhatrapati", "द्वितीय छत्रपति", "1657–1689 CE (Reign 1681–1689)",
             n_shiv, char_by_name.get("Chhatrapati Sambhaji Maharaj"), cat_by_slug.get("sambhaji-maharaj"), period_by_slug.get("swarajya-era"),
             "Scholar of Budhbhushanam who defended Swarajya against the Mughal empire for eight years.", "बुधभूषणम् के रचयिता जिन्होंने मुगल साम्राज्य से आठ वर्षों तक स्वराज्य की रक्षा की।"],
        )
        dbm.qexec(
            "INSERT INTO dynasty_nodes (tree_group,name_en,name_hi,title_en,title_hi,reign_label,parent_id,character_id,category_id,period_id,bio_en,bio_hi,sort_order,is_published) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,4,1)",
            ["Swarajya (Bhosale)", "Maharani Yesubai (Regent Protector)", "महारानी येसूबाई",
             "Queen of Swarajya", "स्वराज्य की महारानी", "c. 1659–1730 CE",
             n_shiv, char_by_name.get("Maharani Yesubai"), cat_by_slug.get("sambhaji-maharaj"), period_by_slug.get("swarajya-era"),
             "Preserved Maratha royal continuity through the 1689 Raigad siege and subsequent decades.", "1689 के रायगढ़ संकट के बाद भी मराठा नेतृत्व की निरंतरता बनाए रखी।"],
        )

    # 13. Register existing uploaded images into media_assets if media_assets is empty
    if not dbm.qval("SELECT COUNT(*) FROM media_assets"):
        for ch in dbm.qall("SELECT id, name, image FROM characters WHERE image IS NOT NULL AND image != ''"):
            dbm.qexec(
                "INSERT INTO media_assets (entity_type,entity_id,file_path,title,alt_text,caption_en,caption_hi,attribution,license_name,usage_notes,is_primary) "
                "VALUES ('character',%s,%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [ch["id"], ch["image"], ch["name"], f"Portrait of {ch['name']}", f"Portrait illustration of {ch['name']}",
                 f"{ch['name']} का चित्र", "Local project archive", "Verify original source/license in Admin Media",
                 "Pre-existing uploaded image in project archive; update attribution/license before external publishing."],
            )
        for pl in dbm.qall("SELECT id, name, image FROM places WHERE image IS NOT NULL AND image != ''"):
            dbm.qexec(
                "INSERT INTO media_assets (entity_type,entity_id,file_path,title,alt_text,caption_en,caption_hi,attribution,license_name,usage_notes,is_primary) "
                "VALUES ('place',%s,%s,%s,%s,%s,%s,%s,%s,%s,1)",
                [pl["id"], pl["image"], pl["name"], f"View of {pl['name']}", f"Historical view of {pl['name']}",
                 f"{pl['name']} का दृश्य", "Local project archive", "Verify original source/license in Admin Media",
                 "Pre-existing uploaded image in project archive; update attribution/license before external publishing."],
            )

    # 14. Default settings (insert only if missing)
    for k, v in DEFAULT_SETTINGS.items():
        if dbm.qone("SELECT k FROM settings WHERE k=%s", [k]) is None:
            dbm.upsert_setting(k, v)
    if not dbm.qval("SELECT v FROM settings WHERE k='featured_story_id'") and story_by_title:
        feat_id = story_by_title.get("Chhatrapati Shivaji Maharaj: The Making of Swarajya") or next(iter(story_by_title.values()))
        dbm.upsert_setting("featured_story_id", str(feat_id))
    if not dbm.qval("SELECT v FROM settings WHERE k='featured_character_id'") and char_by_name:
        fc_id = char_by_name.get("Chhatrapati Shivaji Maharaj") or next(iter(char_by_name.values()))
        dbm.upsert_setting("featured_character_id", str(fc_id))
    if not dbm.qval("SELECT v FROM settings WHERE k='featured_place_id'") and place_by_name:
        fp_id = place_by_name.get("Raigad Fort") or next(iter(place_by_name.values()))
        dbm.upsert_setting("featured_place_id", str(fp_id))

    dbm.upsert_setting("seed_v2_done", "1")
