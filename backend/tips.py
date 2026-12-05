"""Rule-based farming advice: crop tips, season tips, soil/weather advice."""
from backend import config as C
from backend.utils import pretty

# crop -> (sowing, water, soil, care)
CROP_TIPS = {
    "rice": ("Sow at monsoon onset (Jun-Jul); transplant 20-25 day old seedlings.", "Keep 2-5 cm standing water during tillering; drain 10 days before harvest.", "Clay-loam that holds water, pH 5.5-6.5.", "Split nitrogen into 3 doses; scout for blast and stem borer."),
    "wheat": ("Sow in late Oct-Nov when day temperature falls below 25°C.", "4-6 irrigations: crown root, tillering, jointing, flowering, grain filling.", "Well-drained loam, pH 6.0-7.5.", "Use certified seed; control weeds within 30-40 days; watch for yellow rust."),
    "maize": ("Sow with first monsoon rain (Kharif) or Oct-Nov (Rabi).", "Critical at tasseling and silking; avoid waterlogging.", "Fertile loam, pH 5.8-7.0.", "Apply nitrogen in 3 splits; earth-up at knee height."),
    "chickpea": ("Sow Oct-Nov after monsoon on residual moisture.", "1-2 light irrigations (branching, pod filling); avoid excess water.", "Light loam, pH 6.5-7.5.", "Treat seed with Rhizobium; pinch tips at 30-40 days to boost branching."),
    "kidneybeans": ("Sow Mar-Apr (hills) or Jun-Jul; needs cool nights.", "Moderate, regular irrigation; sensitive to waterlogging.", "Well-drained loam, pH 5.5-6.0.", "Provide support for climbing types; watch for rust and anthracnose."),
    "pigeonpeas": ("Sow Jun-Jul with monsoon; works well as an intercrop.", "Mostly rainfed; irrigate at flowering if dry.", "Deep well-drained soil, pH 5.0-6.5.", "Control pod borer; thin to 1 plant every 20 cm."),
    "mothbeans": ("Sow Jul-Aug; very drought tolerant.", "Needs little water; one irrigation at flowering if dry.", "Sandy loam, pH 6.5-7.5.", "Keep fields weed free for the first 30 days."),
    "mungbean": ("Sow Mar-Apr (summer) or Jul (Kharif); matures in 60-70 days.", "2-3 light irrigations in summer crop.", "Loam, pH 6.2-7.2.", "Inoculate with Rhizobium; control whitefly (yellow mosaic virus)."),
    "blackgram": ("Sow Jun-Jul (Kharif) or Feb-Mar (summer).", "Light irrigation at flowering and pod filling.", "Loam / clay-loam, pH 6.5-7.5.", "Use resistant varieties against yellow mosaic virus."),
    "lentil": ("Sow late Oct-Nov.", "1-2 irrigations only; cannot stand waterlogging.", "Loam, pH 6.0-7.5.", "Seed treatment with Rhizobium; control rust and wilt."),
    "pomegranate": ("Plant Jul-Aug or Feb-Mar, 5 x 5 m spacing.", "Drip irrigation; avoid irregular watering (fruit cracking).", "Well-drained loam, pH 6.5-7.5.", "Prune for 4-5 main stems; bag fruits against pests."),
    "banana": ("Plant Jun-Jul or Feb-Mar using tissue-culture plants.", "Frequent light irrigation; never let it dry out.", "Rich loam, pH 6.0-7.5.", "Heavy potash and nitrogen demand; remove side suckers regularly."),
    "mango": ("Plant at the start of monsoon in 10 x 10 m pits.", "Water young trees regularly; stop irrigation 2 months before flowering.", "Deep loam, pH 5.5-7.5.", "Prune after harvest; control hoppers at flowering."),
    "grapes": ("Prune in Oct (Maharashtra/Karnataka) for the main crop.", "Drip irrigation; reduce water at ripening.", "Well-drained sandy loam, pH 6.5-7.5.", "Needs high potash; manage downy mildew with timely sprays."),
    "watermelon": ("Sow Jan-Mar in warm soil (above 20°C).", "Regular watering until fruit set, then reduce for sweeter fruit.", "Sandy loam, pH 6.0-7.0.", "Use mulch; pollinators are essential at flowering."),
    "muskmelon": ("Sow Feb-Mar; needs hot dry weather at ripening.", "Drip is ideal; avoid wetting leaves.", "Sandy loam, pH 6.0-7.0.", "Restrict to 2-3 fruits per vine; control powdery mildew."),
    "apple": ("Plant Dec-Feb (dormant season) in cool hill regions.", "Needs 1000+ chilling hours; irrigate in dry spells.", "Deep loam, pH 5.5-6.5.", "Prune every winter; use pollinizer varieties."),
    "orange": ("Plant Jul-Aug or Feb-Mar.", "Drip irrigation; moisture stress at flowering reduces fruit set.", "Well-drained loam, pH 6.0-7.5.", "Control citrus psylla and canker; apply zinc/iron if leaves yellow."),
    "papaya": ("Transplant Sep-Oct or Feb-Mar.", "Frequent light watering; very sensitive to waterlogging.", "Sandy loam, pH 6.0-7.0.", "Keep 1 male per 10 plants; control papaya ringspot virus."),
    "coconut": ("Plant at the start of monsoon in 1 m pits.", "Basin irrigation every 4-7 days in dry months.", "Sandy loam / coastal soil, pH 5.2-8.0.", "Apply common salt + organic manure; manage rhinoceros beetle."),
    "cotton": ("Sow May-Jun with irrigation or on monsoon onset.", "Avoid stress at flowering and boll formation.", "Deep black or alluvial soil, pH 6.0-8.0.", "Use Bt hybrids; scout for pink bollworm and whitefly."),
    "jute": ("Sow Mar-May; harvest at 100-120 days.", "Needs warm humid weather and 150+ mm monthly rain.", "Alluvial loam, pH 6.0-7.5.", "Thin to 5-7 cm spacing; ret in clean slow-running water."),
    "coffee": ("Plant in shade at the start of monsoon.", "Blossom showers in Mar-Apr trigger flowering; irrigate if absent.", "Rich forest loam, pH 6.0-6.5.", "Maintain 40-50% shade; control berry borer."),
    "soybean": ("Sow mid Jun-early Jul with monsoon.", "Critical at flowering and pod fill; drain excess water.", "Well-drained loam, pH 6.0-7.5.", "Rhizobium + PSB seed treatment; control stem fly and girdle beetle."),
    "groundnut": ("Sow Jun-Jul (Kharif) or Jan (Rabi).", "Irrigate at pegging and pod development.", "Light sandy loam, pH 6.0-7.0.", "Apply gypsum at flowering for pod filling."),
    "bajra": ("Sow Jul with monsoon; thrives in dry zones.", "Rainfed; one irrigation at flowering if dry.", "Sandy loam, pH 6.5-7.5.", "Thin early; control downy mildew with resistant hybrids."),
    "jowar": ("Sow Jun-Jul (Kharif) or Sep-Oct (Rabi).", "Drought tolerant; irrigate at boot leaf stage if possible.", "Medium black soil, pH 6.0-8.0.", "Control shoot fly with timely sowing."),
    "gram": ("Sow Oct-Nov.", "1-2 irrigations at branching and pod filling.", "Loam, pH 6.5-7.5.", "Rhizobium seed treatment; watch for pod borer and wilt."),
    "mustard": ("Sow Oct-Nov.", "1-2 irrigations at branching and flowering.", "Loam, pH 6.0-7.5.", "Apply sulphur for higher oil content; control aphids in Jan."),
    "barley": ("Sow Nov, tolerates poorer soils and salinity.", "2-3 irrigations are enough.", "Loam, pH 6.5-8.0.", "Lower nitrogen need than wheat; control loose smut via seed treatment."),
}

SEASON_TIPS = {
    "Kharif": "Kharif (Jun-Oct): rain-fed season. Prepare drainage channels and choose varieties that tolerate waterlogging.",
    "Rabi": "Rabi (Nov-Mar): cool, dry season. Plan assured irrigation and protect crops from frost and terminal heat.",
    "Zaid": "Zaid (Mar-Jun): short hot season. Use mulching, drip irrigation and short-duration varieties.",
}


def get_crop_tips(crop: str) -> list:
    t = CROP_TIPS.get(str(crop).lower())
    if not t:
        return ["Follow local agriculture department recommendations for sowing time, irrigation and pest control."]
    return [f"**Sowing:** {t[0]}", f"**Water:** {t[1]}", f"**Soil:** {t[2]}", f"**Care:** {t[3]}"]


def soil_advice(N=None, P=None, K=None, ph=None, temperature=None, humidity=None, rainfall=None) -> list:
    out = []
    if N is not None:
        if N < 40:
            out.append("Nitrogen is low: add urea or compost, or rotate with legumes.")
        elif N > 120:
            out.append("Nitrogen is high: cut urea doses to avoid lodging and leaching.")
    if P is not None:
        if P < 30:
            out.append("Phosphorus is low: apply DAP or single super phosphate at sowing.")
        elif P > 100:
            out.append("Phosphorus is high: skip phosphate fertiliser this season.")
    if K is not None:
        if K < 30:
            out.append("Potassium is low: apply muriate of potash or wood ash.")
        elif K > 150:
            out.append("Potassium is high: no extra potash needed.")
    if ph is not None:
        if ph < 5.5:
            out.append("Soil is acidic: apply agricultural lime (2-4 q/ha) to raise pH.")
        elif ph > 8.0:
            out.append("Soil is alkaline: add gypsum and organic matter to lower pH.")
    if rainfall is not None:
        if rainfall < 40:
            out.append("Rainfall is low: plan drip or sprinkler irrigation and use mulch.")
        elif rainfall > 200:
            out.append("Rainfall is high: ensure field drainage and raised beds.")
    if temperature is not None:
        if temperature > 35:
            out.append("High heat: irrigate in the evening, mulch, and choose heat-tolerant varieties.")
        elif temperature < 12:
            out.append("Cold conditions: protect seedlings from frost with covers or light irrigation.")
    if humidity is not None and humidity > 85:
        out.append("High humidity: fungal disease risk is high. Improve spacing and scout often.")
    return out or ["Soil and weather values are within a comfortable range. Maintain regular monitoring."]


def yield_advice(v: dict) -> list:
    """Advice from yield-form inputs (crop, season, rainfall, temperature, fertilizer, pesticide, soil_quality)."""
    out = []
    crop = v.get("crop")
    if crop in C.YIELD_CROPS:
        _, rain_opt, temp_opt, _ = C.YIELD_CROPS[crop]
        r = v["rainfall"]
        if r < 0.6 * rain_opt:
            out.append(f"Rainfall ({r:.0f} mm) is well below the ~{rain_opt} mm {pretty(crop)} prefers: arrange supplementary irrigation.")
        elif r > 1.6 * rain_opt:
            out.append(f"Rainfall ({r:.0f} mm) is well above the ~{rain_opt} mm {pretty(crop)} prefers: improve drainage.")
        if abs(v["temperature"] - temp_opt) > 5:
            out.append(f"Temperature ({v['temperature']:.0f}°C) is far from the ideal ~{temp_opt}°C: adjust sowing date or variety.")
    if v["fertilizer"] < 60:
        out.append("Fertiliser use is low; a soil test can show how much extra NPK will pay back.")
    elif v["fertilizer"] > 200:
        out.append("Fertiliser use is very high; returns diminish and runoff risk rises. Consider split doses.")
    if v["soil_quality"] < 4:
        out.append("Soil quality is poor: add farmyard manure or compost and use green manure crops.")
    if v["pesticide"] > 5:
        out.append("Pesticide use is high: adopt integrated pest management to cut cost and residue.")
    if v.get("season") in SEASON_TIPS:
        out.append(SEASON_TIPS[v["season"]])
    return out or ["Inputs look balanced. Keep monitoring crop health through the season."]
