"""
Builds index.html from content.json + hardcoded structured datasets.
Run with: python _build_html.py
This is the source-of-truth generator for the page structure. Re-run to rebuild.
"""
import json, html, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT,'content.json'),'r', encoding='utf-8') as f:
    DATA = json.load(f)

def esc(s): return html.escape(s)

# ──────────────────────────────────────────────────────────────────────────────
# Datasets
# ──────────────────────────────────────────────────────────────────────────────

ROLES = [
    {"code":"SL","name":"SQUAD LEADER","icon":"sl","starter":False,
     "desc":"The Squad Leader directs squad-level operations, coordinating movement, cohesion, communication, and fires. They maintain situational awareness through the B-TAK system, ensuring their squad operates effectively with the rest of the platoon."},
    {"code":"FTL","name":"FIRETEAM LEADER","icon":"ftl","starter":False,
     "desc":"The Fireteam Leader commands a small unit within the squad, directing movement, target acquisition, and tactical positioning. They coordinate suppressive fire and maintain fireteam cohesion during maneuvers and engagements."},
    {"code":"GTL/HTL","name":"GUN / HAT TEAM LEADER","icon":"gtl","starter":False,
     "desc":"Gun and HAT Team Leaders direct crew-served weapons, selecting positions and managing fire to maximize effect."},
    {"code":"RFL","name":"RIFLEMAN","icon":"rfl","starter":True,
     "desc":"Riflemen are tasked with engaging targets and maintaining security."},
    {"code":"AR","name":"AUTOMATIC RIFLEMAN","icon":"ar","starter":True,
     "desc":"The Automatic Rifleman provides sustained suppressive fire to shape engagements and support maneuver. They operate the squad's light machine gun, apply suppression, and cover advances, enabling teammates to close with the enemy, reposition, or withdraw."},
    {"code":"MED","name":"MEDIC","icon":"med","starter":False,
     "desc":"The Medic is responsible for treating casualties and keeping their squad combat-effective. They stabilize wounded teammates and manage trauma under fire. Medics have access to special supplies like Blood Bags, Stimulants and Depressants."},
    {"code":"GRN","name":"GRENADIER","icon":"grn","starter":True,
     "desc":"The Grenadier provides indirect fire support for the squad, engaging enemies behind cover or in defilade and disrupting fortified positions. Equipped with a grenade launcher, they deliver explosive capabilities where direct fire is ineffective."},
    {"code":"MG","name":"MACHINE GUNNER","icon":"mg","starter":False,
     "desc":"Machine Gunners work with Gun Team Leaders or Assistant Gunners to deliver high-volume suppressive fire that dominates open ground, fixes enemy forces in place and allows friendly elements to maneuver effectively."},
    {"code":"AT","name":"ANTI-TANK GUNNER","icon":"at","starter":False,
     "desc":"The Anti-Tank Gunners provide the squad's primary anti-armor and anti-fortification capability. Armed with a shoulder-fired launcher, they engage vehicles, fortified positions, and enemy concentrations."},
    {"code":"HAT","name":"HEAVY ANTI-TANK GUNNER","icon":"at","starter":False,
     "desc":"The Heavy Anti-Tank Gunner operates the platoon's crew-served, high-penetration weapons to defeat armored threats and hardened positions. They work with the HAT Team Leader to acquire targets and time shots to deliver decisive strikes with a wide range of munitions."},
]

KEYBINDS = {
    "MOVEMENT": [
        ("Movement","WASD"),("Lean Left / Right","Q / E"),("Sprint","Shift"),("Crouch","C"),
        ("Toggle Run / Walk","Capslock"),("Variable Crouch","C + Mouse Wheel"),
        ("Vault / Climb / Drop","Hold Spacebar"),("Variable Walk","WASD + Mouse Wheel"),("Prone","Z"),
    ],
    "WEAPON": [
        ("Fire Weapon","LMB"),("Aim Down Sight","RMB"),("Standard Reload","R"),
        ("Mag / Munition Check","Ctrl + R"),("Fast Reload","Double-Tap R"),
        ("Equip Grenade","G"),("Grenade Menu","Hold G"),
        ("Zeroing Up","X + MWU"),("Zeroing Down","X + MWD"),
        ("High Ready","Spacebar"),("Change Fire Mode","1"),("Check Fire Mode","Ctrl + F"),
    ],
    "EQUIPMENT": [
        ("Primary Weapon","1"),("Secondary Weapon","2"),("Special Weapon","3"),
        ("Special Equipment","4"),("Check Equipment","Ctrl + T"),("Options Menu","Esc"),
    ],
    "COMMUNICATION": [
        ("Proximity Voice","Hold V"),("Squad Radio","Hold B"),("Command Radio","Hold N"),
    ],
    "WATCH / B-TAK": [
        ("Look at Watch","Hold Tab"),("Zoom Watch In / Out","Tab + Mouse Wheel"),
        ("Open B-TAK Map","M"),
    ],
    "MEDICAL": [
        ("Medical Menu","Hold H"),("Apply Tourniquet","LMB on Limb"),
        ("Apply Bandage","RMB on Body Part"),("Apply Stimulant","MWU Anywhere"),
        ("Apply Depressant","MWD Anywhere"),("Apply Blood Bag","MMB on Limb"),
    ],
}

HEALTH_STATES = [
    {"key":"ambulatory","label":"AMBULATORY","color":"--ok",
     "desc":"Standard state. Full access to all role abilities, movement, and communication. Slow blood regeneration with no active wounds."},
    {"key":"incapacitated","label":"INCAPACITATED","color":"--warn",
     "desc":"Ragdolled. Cannot move. Stripped of most abilities — but can still talk on local & radio and check own health with [H]."},
    {"key":"unconscious","label":"UNCONSCIOUS","color":"--warn",
     "desc":"Helpless. No abilities, cannot look or speak. Solid black visual with occasional eye flicker. Chance to regain consciousness based on overall health."},
    {"key":"grace","label":"GRACE STATE","color":"--rust",
     "desc":"Activates when blood reaches zero. Lasts 300 seconds. Player can be stabilized within this window. Cannot be affected by drugs. Vulnerable to additional injury."},
    {"key":"dead","label":"DEAD","color":"--ink2",
     "desc":"Grace timer expired. Lose a life. Sent to the deployment screen to select a new spawn location."},
]

FACTIONS = [
    {"key":"rangers","name":"RANGER REGIMENT","origin":"U.S. ARMY","type":"CONVENTIONAL","lives":3,
     "art":"rangers.webp",
     "doctrine":"Find · Fix · Finish",
     "summary":"The U.S. Army's premier light infantry — exceptional firepower, robust medical capabilities, body armor. A Ranger platoon consists of three Rifle Squads and one Weapons Squad with medium machine guns and heavy anti-tank systems. Excels when squads communicate, synchronize fires, and execute deliberate assaults.",
     "playstyle":"Maintain tight coordination between squads. Ensure mutual support across the platoon to avoid being overrun. Deploy the Weapons Squad cohesively as overwatch — or attach gun teams individually to Rifle Squads to enhance their firepower. Balance overwhelming firepower with the cohesion that defines the Regiment."},
    {"key":"satyr","name":"SATYR PMC","origin":"RUSSIAN-FUNDED","type":"CONVENTIONAL","lives":3,
     "art":"satyr.webp",
     "doctrine":"Initiative · Aggression · Adaptation",
     "summary":"Ex-special operations veterans, contractors, and opportunists. Pragmatic and unrestrained. Looser standards, high autonomy, results over regulation. Four line squads organized into assault and support fireteams. Flexible command culture that rewards initiative and aggression.",
     "playstyle":"Mobility, aggression, and rapid exploitation of enemy weaknesses. Each squad carries enough firepower to suppress, maneuver, and eliminate without external support. Seize the initiative — exploit speed and superior squad-level firepower to outmaneuver heavier forces, striking before they can reorganize."},
    {"key":"alzalaam","name":"AL-ZALAAM","origin":"REGIONAL GUERRILLA","type":"UNCONVENTIONAL","lives":4,
     "art":"alzalaam.webp",
     "doctrine":"See first · Decide first · Strike first",
     "summary":"Tribal militias, warlords, and ideological cells under a loose banner of resistance. Decentralized, deeply embedded in local population, intimate knowledge of terrain. Lightly equipped with captured, improvised, and black-market weaponry. Compensate through numbers, speed, and asymmetric warfare.",
     "playstyle":"Patience, positioning, and controlled aggression. Disperse elements to reduce detection. Establish small observation posts overlooking likely avenues of approach. When an isolated enemy is confirmed, swarm it with overwhelming numerical superiority. Make every small element appear larger than it is — employ deception and timing to amplify your presence."},
]

# ──────────────────────────────────────────────────────────────────────────────
# Section renderers
# ──────────────────────────────────────────────────────────────────────────────

def chapter_para(p):
    return f'<p class="para"><span class="para-num">{esc(p["id"])}</span><span class="para-body">{esc(p["text"])}</span></p>'

def section_intro():
    ch = DATA["chapters"][0]
    paras = "\n".join(chapter_para(p) for p in ch["paragraphs"])
    return f'''
<section class="chapter" id="ch-1" data-chapter="1">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">01</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 01 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body two-col">
    <div class="col-main">
      <h3 class="sub">What is Bellum?</h3>
      {chapter_para(ch["paragraphs"][0])}
      {chapter_para(ch["paragraphs"][1])}
      <h3 class="sub">What to Expect</h3>
      {chapter_para(ch["paragraphs"][2])}
      {chapter_para(ch["paragraphs"][3])}
    </div>
    <aside class="col-aside">
      <div class="briefing-card">
        <div class="briefing-card-head">— THE BRIEFING —</div>
        <ul class="briefing-list">
          <li>Tactical FPS &mdash; near-future Africa</li>
          <li>Conventional vs Unconventional infantry</li>
          <li>Three factions: Rangers · SATYR · al-Zalaam</li>
          <li>Rewards positioning, teamwork, communication</li>
          <li>Fog of war is permanent &mdash; not a feature toggle</li>
        </ul>
      </div>
    </aside>
  </div>
</section>'''

def section_install():
    ch = DATA["chapters"][1]
    paras = "\n".join(chapter_para(p) for p in ch["paragraphs"])
    return f'''
<section class="chapter" id="ch-2" data-chapter="2">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">02</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 02 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body">
    {paras}
    <div class="callout signal">
      <div class="callout-label">DOWNLOAD</div>
      <code class="callout-code">https://astarte.launcher.link/download</code>
    </div>
    <div class="callout warn">
      <div class="callout-label">INSTALL DRIVE</div>
      <p>Install on your fastest drive available. <strong>NVMe SSD &gt; SATA SSD &gt; HDD</strong> &mdash; drive speed materially affects in-game performance.</p>
    </div>
    <div class="screenshot-grid">
      <figure class="shot"><img src="assets/img/pdf/p07_1.webp" loading="lazy" alt="Astarte launcher login"><figcaption>FIG 2-1 — Launcher Login</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p08_1.webp" loading="lazy" alt="Install Bellum"><figcaption>FIG 2-2 — Install</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p09_1.webp" loading="lazy" alt="Gameplay settings"><figcaption>FIG 2-3 — Gameplay Settings</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p10_1.webp" loading="lazy" alt="Video settings"><figcaption>FIG 2-4 — Video Settings</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p10_2.webp" loading="lazy" alt="Audio settings"><figcaption>FIG 2-5 — Audio Settings</figcaption></figure>
    </div>
  </div>
</section>'''

def section_join():
    ch = DATA["chapters"][2]
    return f'''
<section class="chapter" id="ch-3" data-chapter="3">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">03</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 03 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body two-col">
    <div class="col-main">
      <h3 class="sub">Launcher Server Browser</h3>
      {chapter_para(ch["paragraphs"][0])}
      <h3 class="sub">In-Game Server Browser</h3>
      {chapter_para(ch["paragraphs"][1])}
      <div class="callout">
        <div class="callout-label">QUEUE TIP</div>
        <p>Players may queue for up to <strong>3 servers simultaneously</strong> &mdash; the first to open a slot wins.</p>
      </div>
    </div>
    <aside class="col-aside">
      <figure class="shot"><img src="assets/img/pdf/p11_1.webp" loading="lazy" alt="Launcher server browser"><figcaption>FIG 3-1</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p12_1.webp" loading="lazy" alt="In-game server browser"><figcaption>FIG 3-2</figcaption></figure>
    </aside>
  </div>
</section>'''

def section_deploy():
    ch = DATA["chapters"][3]
    return f'''
<section class="chapter" id="ch-4" data-chapter="4">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">04</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 04 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body">
    <h3 class="sub">Anatomy of the Deployment Menu</h3>
    {chapter_para(ch["paragraphs"][0])}
    <figure class="shot wide"><img src="assets/img/pdf/p13_1.webp" loading="lazy" alt="Deployment menu"><figcaption>FIG 4-1 — Deployment Menu &mdash; (1) Squad/Role · (2) Spawn · (3) Tac Map · (4) Spectate</figcaption></figure>
    <div class="two-col">
      <div class="col-main">
        <h3 class="sub">Squad and Role Selection</h3>
        {chapter_para(ch["paragraphs"][1])}
      </div>
      <div class="col-main">
        <h3 class="sub">Spawn Selection</h3>
        {chapter_para(ch["paragraphs"][2])}
        <figure class="shot"><img src="assets/img/pdf/p14_1.webp" loading="lazy" alt="Spawn selection"><figcaption>FIG 4-2</figcaption></figure>
      </div>
    </div>
  </div>
</section>'''

def section_roles():
    ch = DATA["chapters"][4]
    role_cards = "\n".join(f'''
      <article class="role-card{' starter' if r["starter"] else ''}" data-role="{r["code"]}" data-starter="{str(r["starter"]).lower()}" tabindex="0">
        <div class="role-icon-wrap">
          <img src="assets/img/roles/{r["icon"]}.png" loading="lazy" alt="{r["code"]} icon">
        </div>
        <div class="role-meta">
          <div class="role-code">{esc(r["code"])}</div>
          <div class="role-name">{esc(r["name"])}</div>
        </div>
        <div class="role-desc">{esc(r["desc"])}</div>
        {('<div class="role-tag">RECOMMENDED FOR NEW PLAYERS</div>' if r["starter"] else '')}
      </article>''' for r in ROLES)
    return f'''
<section class="chapter" id="ch-5" data-chapter="5">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">05</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 05 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">ROLES <span>10</span></div>
  </header>
  <div class="chapter-body">
    {chapter_para(ch["paragraphs"][0])}
    <div class="role-controls">
      <div class="role-filter-label">FILTER ROSTER</div>
      <div class="role-filters" role="tablist">
        <button class="rfltr active" data-filter="all">ALL ROLES</button>
        <button class="rfltr" data-filter="starter">RECOMMENDED FOR NEW PLAYERS</button>
        <button class="rfltr" data-filter="leadership">LEADERSHIP</button>
        <button class="rfltr" data-filter="weapons">WEAPONS</button>
      </div>
    </div>
    <div class="role-grid" id="role-grid">
      {role_cards}
    </div>
    {chapter_para(ch["paragraphs"][1])}
  </div>
</section>'''

def section_controls():
    ch = DATA["chapters"][5]
    paras = "\n".join(chapter_para(p) for p in ch["paragraphs"])
    keyrows = ""
    for group, binds in KEYBINDS.items():
        keyrows += f'<tr class="kb-group-row" data-group="{esc(group)}"><td colspan="2">{esc(group)}</td></tr>\n'
        for action, key in binds:
            keyrows += f'<tr class="kb-row" data-group="{esc(group)}" data-search="{esc((action + " " + key).lower())}"><td class="kb-action">{esc(action)}</td><td class="kb-key"><kbd>{esc(key)}</kbd></td></tr>\n'
    return f'''
<section class="chapter" id="ch-6" data-chapter="6">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">06</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 06 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body">
    {paras}
    <div class="keybind-block">
      <div class="keybind-head">
        <h3 class="sub">All Keybinds</h3>
        <div class="kb-search-wrap">
          <input type="text" id="kb-search" class="kb-search" placeholder="search keybinds…" aria-label="Search keybinds" />
          <div class="kb-search-hint"><kbd>/</kbd> to focus</div>
        </div>
      </div>
      <table class="kb-table">
        <tbody>
{keyrows}
        </tbody>
      </table>
      <div class="kb-empty" hidden>NO MATCHES — TRY ANOTHER QUERY</div>
    </div>
  </div>
</section>'''

def section_btak():
    ch = DATA["chapters"][6]
    return f'''
<section class="chapter" id="ch-7" data-chapter="7">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">07</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 07 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">DEVICES <span>2</span></div>
  </header>
  <div class="chapter-body">
    <div class="two-col">
      <div class="col-main">
        <h3 class="sub">Watch Functionality</h3>
        {chapter_para(ch["paragraphs"][0])}
        <div class="device-frame watch">
          <div class="device-label">GPS WATCH &mdash; OPNAV</div>
          <img src="assets/img/pdf/p21_1.webp" loading="lazy" alt="GPS watch screen">
          <div class="device-caption">[TAB] centers · [TAB+MWU/MWD] zooms</div>
        </div>
      </div>
      <div class="col-main">
        <h3 class="sub">B-TAK Functionality</h3>
        {chapter_para(ch["paragraphs"][1])}
        {chapter_para(ch["paragraphs"][2])}
        <div class="device-frame btak">
          <div class="device-label">B-TAK &mdash; HANDHELD ATAK</div>
          <img src="assets/img/pdf/p22_1.webp" loading="lazy" alt="B-TAK interface">
          <div class="device-caption">[M] opens device · (1) win conditions · (2) roster · (3) chat · (4) nav</div>
        </div>
      </div>
    </div>
  </div>
</section>'''

def section_comms():
    ch = DATA["chapters"][7]
    return f'''
<section class="chapter" id="ch-8" data-chapter="8">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">08</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 08 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">NETS <span>3</span></div>
  </header>
  <div class="chapter-body">
    <blockquote class="quote">
      <span class="quote-mark">&ldquo;</span>The secret of war lies in the communications.<span class="quote-mark">&rdquo;</span>
      <cite>— Napoleon Bonaparte</cite>
    </blockquote>
    {chapter_para(ch["paragraphs"][0])}
    <div class="comm-stack">
      <div class="comm-channel" data-channel="local">
        <div class="comm-head"><span class="comm-key"><kbd>V</kbd></span><span class="comm-name">LOCAL PROXIMITY</span></div>
        <div class="comm-wave"><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span></div>
        <div class="comm-body">{esc(ch["paragraphs"][1]["text"])}</div>
      </div>
      <div class="comm-channel" data-channel="squad">
        <div class="comm-head"><span class="comm-key"><kbd>B</kbd></span><span class="comm-name">SQUAD NET</span></div>
        <div class="comm-wave"><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span></div>
        <div class="comm-body">{esc(ch["paragraphs"][2]["text"])}</div>
      </div>
      <div class="comm-channel" data-channel="platoon">
        <div class="comm-head"><span class="comm-key"><kbd>N</kbd></span><span class="comm-name">PLATOON NET</span></div>
        <div class="comm-wave"><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span></div>
        <div class="comm-body">{esc(ch["paragraphs"][3]["text"])}</div>
      </div>
    </div>
    <h3 class="sub">Communication Etiquette</h3>
    <p class="lede">Remember your <strong>ABCs</strong> &mdash; <em>Accurate · Brief · Clear</em>.</p>
    <div class="three-d-card">
      <div class="three-d-head">CONTACT REPORT &mdash; THREE D&apos;s</div>
      <div class="three-d-grid">
        <div><div class="three-d-num">D1</div><div class="three-d-label">DIRECTION</div><div class="three-d-eg">&ldquo;Contact South&rdquo;</div></div>
        <div><div class="three-d-num">D2</div><div class="three-d-label">DISTANCE</div><div class="three-d-eg">&ldquo;300 meters&rdquo;</div></div>
        <div><div class="three-d-num">D3</div><div class="three-d-label">DESCRIPTION</div><div class="three-d-eg">&ldquo;3 infantry, left to right&rdquo;</div></div>
      </div>
      <div class="three-d-foot">&ldquo;Contact south, 300 meters, three infantry moving left to right.&rdquo;</div>
    </div>
    <div class="proword-grid">
      <div class="proword"><kbd>ROGER / CHECK</kbd><span>message received</span></div>
      <div class="proword"><kbd>COPY</kbd><span>information copied</span></div>
      <div class="proword"><kbd>WILCO</kbd><span>will comply</span></div>
      <div class="proword"><kbd>NEGATIVE</kbd><span>no</span></div>
      <div class="proword"><kbd>AFFIRM</kbd><span>yes</span></div>
      <div class="proword"><kbd>OVER</kbd><span>finished — expecting reply</span></div>
      <div class="proword"><kbd>OUT</kbd><span>finished — no reply expected</span></div>
    </div>
  </div>
</section>'''

def section_medical():
    ch = DATA["chapters"][8]
    paras = ch["paragraphs"]
    states_html = "\n".join(
        f'<button class="hs-step" data-state="{s["key"]}" data-color="{s["color"]}"><span class="hs-num">{i+1:02d}</span><span class="hs-label">{esc(s["label"])}</span></button>'
        for i, s in enumerate(HEALTH_STATES)
    )
    state_panels = "\n".join(
        f'<div class="hs-panel" data-panel="{s["key"]}"{(" hidden" if i>0 else "")}><h4>{esc(s["label"])}</h4><p>{esc(s["desc"])}</p>'
        + ('<div class="grace-timer"><div class="grace-bar"></div><div class="grace-text">300 SEC TO STABILIZE</div></div>' if s["key"]=="grace" else '')
        + '</div>'
        for i, s in enumerate(HEALTH_STATES)
    )
    return f'''
<section class="chapter" id="ch-9" data-chapter="9">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">09</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 09 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body">
    <h3 class="sub">Health System</h3>
    {chapter_para(paras[0])}
    {chapter_para(paras[1])}
    <h3 class="sub">Health States &mdash; Interactive</h3>
    <div class="health-flow">
      <div class="hs-steps">{states_html}</div>
      <div class="hs-panels">{state_panels}</div>
    </div>
    <h3 class="sub">Medical Equipment</h3>
    <div class="med-grid">
      <article class="med-card">
        <div class="med-icon" aria-hidden="true">T</div>
        <h4>TOURNIQUETS</h4>
        <p>Immediately staunch all bleeding from a limb. Apply with <kbd>LMB on Limb</kbd>. Convert to bandages as situation allows &mdash; long use raises pain &amp; unconsciousness risk.</p>
      </article>
      <article class="med-card">
        <div class="med-icon" aria-hidden="true">B</div>
        <h4>BANDAGES</h4>
        <p>Permanent wound treatment. <strong>3 sec per wound</strong>, max 10 wounds per body part. Apply with <kbd>RMB on Wound</kbd>.</p>
      </article>
      <article class="med-card medic-only">
        <div class="med-icon" aria-hidden="true">D</div>
        <h4>DEPRESSANTS <span class="med-tag">MEDIC</span></h4>
        <p>Temporarily improve blood condition &amp; reduce pain for <strong>2 minutes</strong>. Apply with <kbd>MWD</kbd> while in radial menu.</p>
      </article>
      <article class="med-card medic-only">
        <div class="med-icon" aria-hidden="true">S</div>
        <h4>STIMULANTS <span class="med-tag">MEDIC</span></h4>
        <p>Wake patients from the Unconscious state. Apply with <kbd>MWU</kbd> while in radial menu.</p>
      </article>
      <article class="med-card medic-only">
        <div class="med-icon" aria-hidden="true">+</div>
        <h4>BLOOD BAGS <span class="med-tag">MEDIC</span></h4>
        <p>Heal-over-time transfusion. Apply with <kbd>MMB on Limb</kbd>. Won't flow through tourniqueted limbs. Multiple bags can run simultaneously.</p>
      </article>
    </div>
    <h3 class="sub">Treatment Checklists &mdash; Interactive</h3>
    <div class="checklist-tabs">
      <button class="cl-tab active" data-cl="basic">BASIC AID</button>
      <button class="cl-tab" data-cl="medic">MEDIC</button>
    </div>
    <ol class="checklist" data-cl="basic">
      <li>Ensure you are out of immediate danger.</li>
      <li>Check if the patient is treatable (not dead).</li>
      <li>Is the patient incapacitated? <em>Yes — ask about wounds &amp; pain. No — go to 4.</em></li>
      <li>Is the patient bleeding? <em>Yes — treat in order of severity: tourniquets, then bandages.</em></li>
      <li>Did the patient lose a lot of blood? <em>Yes — call for a Medic for blood bags.</em></li>
      <li>Is the patient awake? <em>Yes — done. No — return to step 3.</em></li>
    </ol>
    <ol class="checklist" data-cl="medic" hidden>
      <li>Ensure you are out of immediate danger.</li>
      <li>Check if the patient is treatable (not dead).</li>
      <li>Is the patient incapacitated? <em>Optional: depressant to make ambulatory.</em></li>
      <li>Is the patient bleeding? <em>Treat in severity order: tourniquets, then bandages.</em></li>
      <li>Lost a lot of blood? <em>Administer blood bags to limbs.</em></li>
      <li>Awake? <em>Yes — done. No — return to step 3. Optional: stimulant to wake.</em></li>
    </ol>
  </div>
</section>'''

def section_spawn():
    ch = DATA["chapters"][9]
    paras = "\n".join(chapter_para(p) for p in ch["paragraphs"])
    return f'''
<section class="chapter" id="ch-10" data-chapter="10">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">10</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 10 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">PARA <span>{len(ch["paragraphs"])}</span></div>
  </header>
  <div class="chapter-body">
    <div class="lives-card">
      <div class="lives-row"><div class="lives-faction">CONVENTIONAL FORCES</div><div class="lives-pips">●●●</div><div class="lives-count">3 LIVES</div></div>
      <div class="lives-row"><div class="lives-faction">UNCONVENTIONAL FORCES</div><div class="lives-pips">●●●●</div><div class="lives-count">4 LIVES</div></div>
    </div>
    {paras}
    <div class="callout warn">
      <div class="callout-label">TIC — TROOPS IN CONTACT</div>
      <p>Leadership <strong>may not perform Reconstitution</strong> while:</p>
      <ul>
        <li>Engaged by, or actively engaging, the enemy</li>
        <li>Actively wounded</li>
      </ul>
    </div>
  </div>
</section>'''

def section_attrition():
    ch = DATA["chapters"][10]
    paras = "\n".join(chapter_para(p) for p in ch["paragraphs"])
    return f'''
<section class="chapter" id="ch-11" data-chapter="11">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">11</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 11 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">DOCTRINE <span>FFF</span></div>
  </header>
  <div class="chapter-body">
    <blockquote class="quote">
      <span class="quote-mark">&ldquo;</span>Find, Fix, Finish.<span class="quote-mark">&rdquo;</span>
    </blockquote>
    {paras}
    <div class="screenshot-grid">
      <figure class="shot"><img src="assets/img/pdf/p33_1.webp" loading="lazy" alt="Area of Operation"><figcaption>FIG 11-1 — Area of Operation</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p34_1.webp" loading="lazy" alt="QRF notification"><figcaption>FIG 11-2 — QRF Phase Notification</figcaption></figure>
    </div>
  </div>
</section>'''

def section_exploitation():
    ch = DATA["chapters"][11]
    paras = "\n".join(chapter_para(p) for p in ch["paragraphs"])
    return f'''
<section class="chapter" id="ch-12" data-chapter="12">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">12</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 12 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">SIDES <span>2</span></div>
  </header>
  <div class="chapter-body">
    {paras}
    <div class="screenshot-grid">
      <figure class="shot"><img src="assets/img/pdf/p35_1.webp" loading="lazy" alt="Cache placement"><figcaption>FIG 12-1 — Cache Placement</figcaption></figure>
      <figure class="shot"><img src="assets/img/pdf/p36_1.webp" loading="lazy" alt="Counter-cache operations"><figcaption>FIG 12-2 — Counter-Cache Ops</figcaption></figure>
    </div>
    <div class="mode-compare">
      <div class="mode-col">
        <h4>ATTRITION</h4>
        <ul><li>Symmetric force-on-force</li><li>Win by depleting enemy manpower</li><li>Hold the AO center for influence</li></ul>
      </div>
      <div class="mode-col">
        <h4>EXPLOITATION</h4>
        <ul><li>Asymmetric — caches vs counter-cache</li><li>Win by destroying caches OR generating influence</li><li>Intel-driven hunt cycle</li></ul>
      </div>
    </div>
  </div>
</section>'''

def section_tips():
    ch = DATA["chapters"][12]
    fac_tabs = "\n".join(f'<button class="fac-tab{(" active" if i==0 else "")}" data-fac="{f["key"]}">{esc(f["name"])}</button>' for i, f in enumerate(FACTIONS))
    fac_panels = "\n".join(f'''
      <div class="fac-panel{(" active" if i==0 else "")}" data-panel="{f["key"]}">
        <div class="fac-art" style="background-image:url('assets/img/keyart/{f["art"]}')"></div>
        <div class="fac-meta">
          <div class="fac-row"><span>ORIGIN</span><strong>{esc(f["origin"])}</strong></div>
          <div class="fac-row"><span>FORCE TYPE</span><strong>{esc(f["type"])}</strong></div>
          <div class="fac-row"><span>LIVES / OP</span><strong>{f["lives"]}</strong></div>
          <div class="fac-row"><span>DOCTRINE</span><strong>{esc(f["doctrine"])}</strong></div>
        </div>
        <div class="fac-summary"><h4>SUMMARY</h4><p>{esc(f["summary"])}</p></div>
        <div class="fac-playstyle"><h4>PLAYSTYLE</h4><p>{esc(f["playstyle"])}</p></div>
      </div>''' for i, f in enumerate(FACTIONS))
    # First 4 paragraphs are the general tips, then faction playstyles
    general = ch["paragraphs"][:6]
    return f'''
<section class="chapter" id="ch-13" data-chapter="13">
  <header class="chapter-head">
    <div class="chapter-num">CH<span class="chapter-num-big">13</span></div>
    <div class="chapter-title-block">
      <div class="chapter-eyebrow">— CHAPTER 13 ———</div>
      <h2 class="chapter-title">{esc(ch["title"])}</h2>
      <div class="chapter-subtitle">{esc(ch["subtitle"])}</div>
    </div>
    <div class="chapter-stamp">FACTIONS <span>3</span></div>
  </header>
  <div class="chapter-body">
    <div class="tips-grid">
      <div class="tip"><div class="tip-num">01</div><h4>WORK TOGETHER</h4><p>{esc(general[0]["text"])}</p></div>
      <div class="tip"><div class="tip-num">02</div><h4>PAY ATTENTION</h4><p>{esc(general[1]["text"])}</p></div>
      <div class="tip"><div class="tip-num">03</div><h4>COMMUNICATE EFFECTIVELY</h4><p>{esc(general[2]["text"])}</p></div>
      <div class="tip"><div class="tip-num">04</div><h4>BREAK CONTACT</h4><p>{esc(general[3]["text"])}</p></div>
    </div>
    <h3 class="sub">Faction Playstyles &mdash; Interactive</h3>
    <div class="fac-tabs" role="tablist">{fac_tabs}</div>
    <div class="fac-panels">{fac_panels}</div>
  </div>
</section>'''

# ──────────────────────────────────────────────────────────────────────────────
# Top-level page
# ──────────────────────────────────────────────────────────────────────────────

NAV_ITEMS = [
    (1,"INTRODUCTION"),(2,"INSTALL"),(3,"JOIN SERVER"),(4,"DEPLOYMENT"),
    (5,"ROLES"),(6,"CONTROLS"),(7,"WATCH / B-TAK"),(8,"COMMS"),
    (9,"MEDICAL"),(10,"SPAWN"),(11,"ATTRITION"),(12,"EXPLOITATION"),(13,"TIPS"),
]
nav_html = "\n".join(f'<li><a href="#ch-{n}" data-jump="{n}"><span class="nav-num">{n:02d}</span><span class="nav-name">{esc(name)}</span></a></li>' for n, name in NAV_ITEMS)

HEAD = f'''<!doctype html>
<html lang="en" data-mode="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BELLUM — Beginner&apos;s Guide v1.00</title>
  <meta name="description" content="Official Bellum Beginner's Guide. A quick start for early access players. Maintained by Astarte Industries.">
  <link rel="icon" type="image/png" href="assets/img/brand/icon.png">
  <link rel="stylesheet" href="assets/fonts/fonts.css">
  <link rel="stylesheet" href="assets/css/bellum.css">
</head>'''

BODY_OPEN = f'''<body>
<div class="grain" aria-hidden="true"></div>
<div class="scanlines" aria-hidden="true"></div>

<div class="classification top">
  <span class="cls-bar"></span>
  <span class="cls-text">RESTRICTED &mdash; TRAINING USE ONLY &mdash; ASTARTE INDUSTRIES</span>
  <span class="cls-bar"></span>
</div>

<header class="masthead">
  <div class="masthead-inner">
    <div class="masthead-mark">
      <img src="assets/img/brand/icon-w.png" alt="Bellum mark" class="masthead-icon">
      <div class="masthead-titles">
        <div class="masthead-eyebrow">ASTARTE INDUSTRIES &middot; FIELD MANUAL FM&ndash;01</div>
        <h1 class="masthead-title">BELLUM <span>BEGINNER&rsquo;S GUIDE</span></h1>
        <div class="masthead-meta">v1.00 &middot; 2026-04-08 &middot; 13 CHAPTERS &middot; 73 PARAGRAPHS</div>
      </div>
    </div>
    <div class="masthead-controls">
      <div class="reading-progress" aria-label="Reading progress"><div class="rp-bar"></div><div class="rp-text">CH <span id="rp-cur">01</span>/13</div></div>
      <button class="ctrl-btn" id="mode-toggle" aria-pressed="false" title="Toggle paper mode (P)"><span class="ctrl-glyph">▣</span> PAPER</button>
      <button class="ctrl-btn" id="help-toggle" aria-pressed="false" title="Keyboard shortcuts (?)"><span class="ctrl-glyph">?</span> KEYS</button>
      <button class="ctrl-btn print" id="print-btn" title="Print"><span class="ctrl-glyph">⎙</span> PRINT</button>
    </div>
  </div>
</header>

<div class="layout">
  <nav class="toc" aria-label="Chapter navigation">
    <div class="toc-head">— CHAPTERS ———</div>
    <ol class="toc-list">
      {nav_html}
    </ol>
    <div class="toc-foot">
      <div class="toc-foot-line">PUBLISHED</div>
      <div class="toc-foot-val">08 APR 2026</div>
      <div class="toc-foot-line">CLASSIFICATION</div>
      <div class="toc-foot-val">RESTRICTED</div>
      <div class="toc-foot-line">DOCUMENT</div>
      <div class="toc-foot-val">FM-01 v1.00</div>
    </div>
  </nav>

  <main class="content">
    <section class="hero" id="hero">
      <div class="hero-bg" style="background-image:url('assets/img/keyart/hero-sunset.webp')"></div>
      <div class="hero-grid"></div>
      <div class="hero-inner">
        <div class="hero-eyebrow">FIELD MANUAL FM&ndash;01 &middot; ASTARTE INDUSTRIES</div>
        <h2 class="hero-title">BEGINNER&rsquo;S<br>GUIDE</h2>
        <div class="hero-sub">A QUICK&ndash;START GUIDE FOR EARLY ACCESS BELLUM PLAYERS</div>
        <div class="hero-meta-bar">
          <div><span>VERSION</span><strong>v1.00</strong></div>
          <div><span>ISSUED</span><strong>08 APR 2026</strong></div>
          <div><span>CHAPTERS</span><strong>13</strong></div>
          <div><span>PARAGRAPHS</span><strong>73</strong></div>
        </div>
        <div class="hero-cta">
          <a href="#ch-1" class="hero-link">BEGIN BRIEFING <span>↓</span></a>
        </div>
      </div>
      <div class="hero-corner tl"></div>
      <div class="hero-corner tr"></div>
      <div class="hero-corner bl"></div>
      <div class="hero-corner br"></div>
    </section>

    <section class="disclaimer" id="disclaimer">
      <div class="disc-head">— DISCLAIMER ———————————————</div>
      <p>The information and procedures in this document are intended <strong>solely for the video game Bellum</strong> and are not meant for real-world medical or tactical use. This guide is designed to be read from start to end, providing new players to the genre with a structured walkthrough of the core systems, mechanics, and concepts needed to understand and enjoy Bellum.</p>
      <p>Bellum is under active development, and portions of this guide may evolve as the game continues to develop. Future revisions will reflect system updates, balance changes, and community feedback.</p>
      <div class="disc-head">— FOREWORD ————————————————</div>
      <p class="welcome">Welcome to Bellum.</p>
      <p>This guide serves as an introduction for new players beginning their journey in Bellum. It outlines the core mechanics, gameplay principles, and the key differences that set Bellum apart from traditional first-person shooters.</p>
      <p>Unlike most FPS titles, Bellum values <strong>deliberation over speed</strong>, <strong>cohesion over individualism</strong>, and <strong>consequence over convenience</strong>. Every system &mdash; from medical treatment to communication and platoon organization &mdash; is designed to reinforce coordination, teamwork, and situational awareness. Success is not defined by individual performance, but by how effectively your element operates as a unified force under pressure.</p>
      <p>Bellum is more than a game &mdash; it is a collaborative effort between developers, veterans, and players who share a passion for pushing tactical gaming to its limits. It stands as an ongoing pursuit of authenticity, immersion, and meaningful combat experiences. We sincerely thank you for being a part of that journey.</p>
      <div class="disc-sig">— THE ASTARTE INDUSTRIES DEVELOPMENT TEAM</div>
    </section>
'''

BODY_CLOSE = '''
    <footer class="end">
      <div class="end-rule"></div>
      <div class="end-mark">
        <img src="assets/img/brand/wordmark-w.png" alt="Bellum">
      </div>
      <div class="end-text">
        <div>END OF DOCUMENT</div>
        <div class="end-meta">FIELD MANUAL FM&ndash;01 &middot; v1.00 &middot; 08 APR 2026</div>
        <div class="end-meta">Created for the video game Bellum by Astarte Industries.</div>
      </div>
      <div class="end-rule"></div>
    </footer>
  </main>
</div>

<aside class="help-panel" id="help-panel" hidden>
  <div class="help-inner">
    <div class="help-head">— KEYBOARD SHORTCUTS ———</div>
    <dl class="help-list">
      <dt><kbd>J</kbd> / <kbd>↓</kbd></dt><dd>Next chapter</dd>
      <dt><kbd>K</kbd> / <kbd>↑</kbd></dt><dd>Previous chapter</dd>
      <dt><kbd>/</kbd></dt><dd>Focus keybind search</dd>
      <dt><kbd>P</kbd></dt><dd>Toggle paper mode</dd>
      <dt><kbd>?</kbd></dt><dd>Toggle this help</dd>
      <dt><kbd>Esc</kbd></dt><dd>Close this help</dd>
    </dl>
    <button class="help-close" id="help-close">CLOSE</button>
  </div>
</aside>

<div class="classification bottom">
  <span class="cls-bar"></span>
  <span class="cls-text">RESTRICTED &mdash; TRAINING USE ONLY &mdash; ASTARTE INDUSTRIES</span>
  <span class="cls-bar"></span>
</div>

<script src="assets/js/bellum.js"></script>
</body>
</html>'''

# Assemble
sections = "\n".join([
    section_intro(), section_install(), section_join(), section_deploy(),
    section_roles(), section_controls(), section_btak(), section_comms(),
    section_medical(), section_spawn(), section_attrition(),
    section_exploitation(), section_tips(),
])

html_out = HEAD + "\n" + BODY_OPEN + sections + BODY_CLOSE

with open(os.path.join(ROOT,'index.html'),'w', encoding='utf-8') as f:
    f.write(html_out)

print(f"index.html written: {os.path.getsize(os.path.join(ROOT,'index.html'))/1024:.1f} KB")
