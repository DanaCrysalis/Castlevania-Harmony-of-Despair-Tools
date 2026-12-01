"""Nathan's text (CVHDmods mods/nathan, by Dana, carried with permission): his card names and rules, the 100 pair
descriptions and the Tackle, in six languages, as Dana's tools/nathan_cards.py builds them (lines 43-225 below are his,
unchanged but for the name of the MP-cost rewriter), with the MP costs rewritten by his nathan_dss_balance.py
description() at config/nathan_dss_balance.json's "scale" (0.25). Nothing here reads a file or runs Dana's code.

  names(lang)        group 13 of Nathan's package text bank: the 20 card names (Mercury, the ten Attribute Cards, the
                     nine other Action Cards), then the Tackle's name at TACKLE_NAME_INDEX (20)
  descriptions(lang) group 14: the 20 card rules, the 100 pair descriptions (English in every language, as Dana's),
                     then the Tackle's description at TACKLE_DESCRIPTION_INDEX (120)
  tackle(lang)       (name, description) of the Tackle, for the base text banks' skill groups too
  PAIR_MENU_MP       the MP each pair's menu line shows (must equal hodlib/nathan_dss_data.PAIR_MENU_MP)
"""
import math
import re

# Dana's config/nathan_dss_balance.json "scale" and nathan_dss_balance.py cost() / description()
SCALE = 0.25


def _cost(value):
    return max(1, math.ceil(value * SCALE)) if value > 0 else 0


def _balance_description(text):
    def replace(m):
        value = float(m[1])
        unit = m[2]
        amount = value * SCALE if unit == "sec" else _cost(value)
        return f"{amount:g} MP/{unit}"
    text = re.sub(r"(\d+(?:\.\d+)?) MP/(sec|swing|attack|use|cast|bomb|shot)", replace, text)
    return re.sub(r"(\d+) MP per swing", lambda m: f"{_cost(int(m[1]))} MP per swing", text)


LANGS = ("en", "de", "fr", "es", "it", "ja")
# (nathan_cards.py:32, the Action Cards in Dana's order)
ACTIONS = ("Mercury", "Venus", "Jupiter", "Mars", "Diana", "Apollo", "Neptune", "Saturn", "Uranus", "Pluto")

# ---------------------------------------------------------------- Dana's nathan_cards.py:43-225
TACKLE_TEXT={
 'en':('Tackle','Dash forward with a shoulder\ncharge that strikes foes in your\npath.'),
 'de':('Rempler','Schulterangriff nach vorn, der\nGegner auf dem Weg trifft.'),
 'fr':('Charge',"Foncez en avant d'un coup\nd'épaule qui frappe les ennemis."),
 'es':('Placaje','Embiste hacia delante con el\nhombro y golpea a los enemigos.'),
 'it':('Carica','Scatta in avanti con una spallata\nche colpisce i nemici sul cammino.'),
 'ja':('タックル','肩から前方へ突進し、\n進路上の敵を攻撃する。'),
}
TACKLE_NAME_INDEX,TACKLE_DESCRIPTION_INDEX=20,120
# The Martial Art row itself is appended to the base martialartsset.dat by
# nathan_card_drops.py: the game only looks Martial Arts up in the base table.

TEXT={
 'en':(('Mercury','Action Card. With Salamander:\nRB toggles Fire Whip (+5% STR).\nEach whip swing costs 6 MP.'),
       ('Salamander','Fire Attribute Card. Pair with\nMercury to use Fire Whip.\nRB toggles; 6 MP per swing.')),
 'de':(('Merkur','Mit Salamander: RB aktiviert\ndie Feuerpeitsche (+5% STR).\nJeder Peitschenhieb kostet 6 MP.'),
       ('Salamander','Feuer-Attributkarte. Mit Merkur\ndie Feuerpeitsche nutzen.\nRB schaltet um; 6 MP pro Hieb.')),
 'fr':(('Mercure',"Avec Salamandre : RB active\nle fouet de feu (+5% FOR).\nChaque coup coûte 6 PM."),
       ('Salamandre',"Carte de feu. Avec Mercure,\nutilisez le fouet de feu.\nRB : activer/arrêter. 6 PM/coup.")),
 'es':(('Mercurio','Con Salamandra: RB activa\nel látigo de fuego (+5% FUE).\nCada latigazo cuesta 6 PM.'),
       ('Salamandra','Carta de fuego. Con Mercurio,\npermite usar el látigo de fuego.\nRB activa/desactiva. 6 PM/golpe.')),
 'it':(('Mercurio',"Con Salamandra: RB attiva la\nfrusta di fuoco (+5% FOR).\nOgni frustata costa 6 PM."),
       ('Salamandra',"Carta del fuoco. Con Mercurio,\npermette la frusta di fuoco.\nRB attiva/disattiva. 6 PM/colpo.")),
 'ja':(('マーキュリー','サラマンダーと組み合わせると\nRBで炎のムチを切替（STR+5%）。\nムチ攻撃ごとにMPを6消費。'),
       ('サラマンダー','炎の属性カード。マーキュリーと\n組み合わせると炎のムチになる。\nRBで切替。攻撃ごとにMPを6消費。')),
}

# Attribute IDs follow the existing Salamander; passive slot for all ten.
ATTRIBUTES=('Salamander','Serpent','Mandragora','Golem','Cockatrice','Manticore','Griffin','Thunderbird','Unicorn','Black Dog')
COSTS=(6,2,6,8,6,6,10,10,20,40)
STR=(105,71,110,100,110,89,87,100,122,141)
ELEMENTS=('Fire','Ice','Plant','Earth','Stone','Poison','Wind','Lightning','Holy','Dark')
# Card rule texts per language: Mercury's, the shared attribute text, then
# the nine other action cards (same order as ACTIONS[1:]). Each line fits
# the menu box (at most 3 lines of 40 characters).
CARD_RULES={
 'en':('Action Card. Pair with an\nAttribute Card. RB toggles DSS.\nMP is consumed per whip swing.',
       'Attribute Card. Pair with an\nAction Card to use DSS.\nMore copies make the pair stronger.',
       ('Enhancement Action Card.\nRB toggles stat boosts.\nConsumes MP while active.',
        'Shield Action Card.\nRB toggles the equipped shield.\nConsumes MP while active.',
        'Weapon Action Card.\nRB toggles the equipped weapon.\nConsumes MP per attack.',
        'Projectile Action Card.\nRB toggles whip projectiles.\nConsumes MP per whip swing.',
        'Explosive Action Card.\nRB casts the equipped spell directly.\nMP is consumed once per cast.',
        'Resistance Action Card.\nRB toggles a damage resistance.\nConsumes MP while active.',
        'Familiar Action Card.\nRB toggles the equipped familiar.\nConsumes MP per familiar attack.',
        'Summoning Action Card.\nRB casts the equipped summon.\nConsumes MP once per cast.',
        'Special Action Card.\nSalamander: RB casts Item Crash.\nOther pairs: RB toggles the effect.')),
 'de':('Aktionskarte. Mit einer Attribut-\nkarte kombinieren; RB schaltet DSS.\nMP-Verbrauch pro Peitschenhieb.',
       'Attributkarte. Mit einer Aktions-\nkarte für DSS kombinieren. Mehr\nKopien stärken die Kombination.',
       ('Verstärkungs-Aktionskarte.\nRB schaltet Statusboni um.\nVerbraucht MP, solange aktiv.',
        'Schild-Aktionskarte.\nRB schaltet den Schild um.\nVerbraucht MP, solange aktiv.',
        'Waffen-Aktionskarte.\nRB schaltet die Waffe um.\nVerbraucht MP pro Angriff.',
        'Geschoss-Aktionskarte.\nRB schaltet Peitschengeschosse um.\nVerbraucht MP pro Peitschenhieb.',
        'Explosions-Aktionskarte.\nRB wirkt den Zauber direkt.\nMP-Verbrauch pro Zauber.',
        'Resistenz-Aktionskarte.\nRB schaltet eine Resistenz um.\nVerbraucht MP, solange aktiv.',
        'Vertrauten-Aktionskarte.\nRB schaltet den Vertrauten um.\nMP-Verbrauch pro Angriff.',
        'Beschwörungs-Aktionskarte.\nRB wirkt die Beschwörung.\nMP-Verbrauch pro Beschwörung.',
        'Spezial-Aktionskarte.\nSalamander: RB wirkt Item Crash.\nSonst: RB schaltet den Effekt.')),
 'fr':("Carte d'action. À combiner avec\nune carte d'attribut. RB : DSS.\nCoûte des PM à chaque coup.",
       "Carte d'attribut. À combiner avec\nune carte d'action pour le DSS.\nPlus d'exemplaires = plus fort.",
       ("Carte d'action d'amélioration.\nRB active les bonus de stats.\nConsomme des PM tant qu'active.",
        "Carte d'action de bouclier.\nRB active le bouclier équipé.\nConsomme des PM tant qu'active.",
        "Carte d'action d'arme.\nRB active l'arme équipée.\nCoûte des PM à chaque attaque.",
        "Carte d'action de projectile.\nRB active les tirs du fouet.\nCoûte des PM à chaque coup.",
        "Carte d'action explosive.\nRB lance le sort directement.\nCoûte des PM à chaque sort.",
        "Carte d'action de résistance.\nRB active une résistance.\nConsomme des PM tant qu'active.",
        "Carte d'action de familier.\nRB active le familier équipé.\nCoûte des PM à chaque attaque.",
        "Carte d'action d'invocation.\nRB lance l'invocation équipée.\nCoûte des PM par invocation.",
        "Carte d'action spéciale.\nSalamandre : RB lance Item Crash.\nSinon : RB active l'effet.")),
 'es':('Carta de acción. Combínala con\nuna carta de atributo. RB: DSS.\nGasta PM con cada latigazo.',
       'Carta de atributo. Combínala con\nuna carta de acción para el DSS.\nMás copias, combinación más fuerte.',
       ('Carta de acción de mejora.\nRB activa mejoras de atributos.\nGasta PM mientras está activa.',
        'Carta de acción de escudo.\nRB activa el escudo equipado.\nGasta PM mientras está activa.',
        'Carta de acción de arma.\nRB activa el arma equipada.\nGasta PM con cada ataque.',
        'Carta de acción de proyectil.\nRB activa los disparos del látigo.\nGasta PM con cada latigazo.',
        'Carta de acción explosiva.\nRB lanza el hechizo directamente.\nGasta PM con cada hechizo.',
        'Carta de acción de resistencia.\nRB activa una resistencia.\nGasta PM mientras está activa.',
        'Carta de acción de familiar.\nRB activa el familiar equipado.\nGasta PM con cada ataque.',
        'Carta de acción de invocación.\nRB lanza la invocación equipada.\nGasta PM con cada invocación.',
        'Carta de acción especial.\nSalamandra: RB lanza Item Crash.\nOtras: RB activa el efecto.')),
 'it':("Carta azione. Da abbinare a una\ncarta attributo. RB: DSS.\nConsuma PM a ogni frustata.",
       "Carta attributo. Da abbinare a una\ncarta azione per il DSS. Più\ncopie rendono la coppia più forte.",
       ("Carta azione di potenziamento.\nRB attiva i bonus alle statistiche.\nConsuma PM finché è attiva.",
        "Carta azione scudo.\nRB attiva lo scudo equipaggiato.\nConsuma PM finché è attiva.",
        "Carta azione arma.\nRB attiva l'arma equipaggiata.\nConsuma PM a ogni attacco.",
        "Carta azione proiettile.\nRB attiva i colpi della frusta.\nConsuma PM a ogni frustata.",
        "Carta azione esplosiva.\nRB lancia l'incantesimo subito.\nConsuma PM a ogni lancio.",
        "Carta azione resistenza.\nRB attiva una resistenza.\nConsuma PM finché è attiva.",
        "Carta azione famiglio.\nRB attiva il famiglio equipaggiato.\nConsuma PM a ogni attacco.",
        "Carta azione evocazione.\nRB lancia l'evocazione.\nConsuma PM a ogni evocazione.",
        "Carta azione speciale.\nSalamandra: RB lancia Item Crash.\nAltre: RB attiva l'effetto.")),
 'ja':('アクションカード。属性カードと\n組み合わせ、RBでDSSを切替。\nムチ攻撃ごとにMPを消費。',
       '属性カード。アクションカードと\n組み合わせてDSSを使う。\n枚数が多いほど効果が強まる。',
       ('強化のアクションカード。\nRBで能力強化を切替。\n発動中はMPを消費し続ける。',
        '盾のアクションカード。\nRBで装備中の盾を切替。\n発動中はMPを消費し続ける。',
        '武器のアクションカード。\nRBで装備中の武器を切替。\n攻撃ごとにMPを消費。',
        '飛び道具のアクションカード。\nRBでムチの飛び道具を切替。\nムチ攻撃ごとにMPを消費。',
        '爆発のアクションカード。\nRBで魔法を直接発動。\n発動ごとにMPを消費。',
        '耐性のアクションカード。\nRBでダメージ耐性を切替。\n発動中はMPを消費し続ける。',
        '使い魔のアクションカード。\nRBで使い魔を切替。\n使い魔の攻撃ごとにMPを消費。',
        '召喚のアクションカード。\nRBで召喚を発動。\n発動ごとにMPを消費。',
        '特殊のアクションカード。\nサラマンダー：RBでアイテムクラッシュ。\n他の組み合わせ：RBで効果を切替。')),
}
# The Japanese menu uses katakana card names; the others keep CotM's names.
JA_NAMES=dict(zip(('Venus','Jupiter','Mars','Diana','Apollo','Neptune','Saturn','Uranus','Pluto',
                   'Serpent','Mandragora','Golem','Cockatrice','Manticore','Griffin','Thunderbird','Unicorn','Black Dog'),
                  ('ヴィーナス','ジュピター','マーズ','ダイアナ','アポロ','ネプチューン','サターン','ウラヌス','プルート',
                   'サーペント','マンドラゴラ','ゴーレム','コカトリス','マンティコア','グリフォン','サンダーバード','ユニコーン','ブラックドッグ')))
assert set(CARD_RULES)==set(LANGS)
for lang in LANGS:
    mercury,attribute,actions=CARD_RULES[lang]
    assert len(actions)==9 and all(len(t.splitlines())<=3 and max(map(len,t.splitlines()))<=40 for t in (mercury,attribute,*actions)),lang
    name=(lambda n: JA_NAMES.get(n,n)) if lang=='ja' else (lambda n: n)
    rows=list(TEXT[lang])
    rows[0]=(rows[0][0],mercury)
    for i in range(1,10): rows.append((name(ATTRIBUTES[i]),attribute))
    rows[1]=(rows[1][0],attribute)
    for n,text in zip(('Venus','Jupiter','Mars','Diana','Apollo','Neptune','Saturn','Uranus','Pluto'),actions):
        rows.append((name(n),text))
    TEXT[lang]=tuple(rows)
venus=('STR 112%; 4 MP/sec.','DEF +25%; 4 MP/sec.','LCK +25%; 4 MP/sec.','DEF +2% per owned card (max 40%).\n16 MP/sec.','Walking: +1 XP/min per equipped skill.\n2 MP/sec.','Heart MP x2; 2 MP/sec.','INT +25%; 4 MP/sec.','ATK +2% per owned card (max 40%).\n16 MP/sec.','DEF x2, STR 71%; 8 MP/sec.','STR 141%, DEF half; 8 MP/sec.')
# One localized resource per action/attribute pair. The runtime selects the
# text ID using Nathan's current equipped Action Card; no global text mutation.
PAIR_DESCRIPTIONS=[]
for action in ACTIONS:
    for i,attribute in enumerate(ATTRIBUTES):
        if action=='Mercury':
            effect=f'{ELEMENTS[i]} Whip; STR {STR[i]}%.'
            if i==8: effect+=' Heals 1% HP.'
            effect+=f'\n{COSTS[i]} MP/swing.'
        elif action=='Venus':
            effect=venus[i]
        elif i==0 and action in ('Jupiter','Mars','Diana','Apollo','Neptune','Saturn','Pluto'):
            effect={
                'Jupiter':'Two orbiting flame shields.\n4 MP/sec.',
                'Mars':'Fire sword; 110% attack power.\n8 MP/swing.',
                'Diana':'Whip launches a fireball.\n32 MP/swing.',
                'Apollo':'Throw a fire bomb.\n20 MP/bomb.',
                'Neptune':'Fire damage reduced by 50%.\n3 MP/sec.',
                'Saturn':'Bat familiar shoots when you attack.\n4 MP/shot.',
                'Pluto':'Item Crash from your B subweapon.'}[action]
        elif action=='Jupiter' and i==6:
            effect='Shields Nathan while moving.\n4 MP/sec.'
        elif action=='Pluto' and i in (2,4,7):
            effect={2:'Subweapon mastery XP +20%.\n4 MP/sec.',4:'DEF +1%/6 min as Nathan (max 20%).\n8 MP/sec.',7:'ATK +1%/6 min as Nathan (max 20%).\n4 MP/sec.'}[i]
        elif action=='Uranus':
            effect=('Summon fire across nearby enemies.','Summon ice; freezes nearby enemies.','Summon a burst of plant energy.','Summon falling rocks.','Summon petrifying stone attacks.','Summon a cloud of poison.','Summon a sweeping wind attack.','Summon nearby lightning strikes.','Heals you and nearby allies for 16% HP.','Summon darkness; hits heal 1% HP.')[i]
            effect+=f'\n{(160,120,100,100,200,80,100,200,100,100)[i]} MP/cast.'
        else:
            descriptions={
              'Jupiter':('Two flame shields.','Four fast orbiting ice shields.','Recover HP while standing still.','Extended post-hit invulnerability.','Stone immunity; movement slowed.','Damaging poison mist.','Shield while moving.','Incoming damage is halved.','Holy barrier blocks enemy shots.','Dark cloud; poisons Nathan.'),
              'Mars':('Fire sword.','Fast ice sword.','Large plant sword.','Hammer plus a ground quake.','Stone blades.','Poison claws strike twice.','Hold X to charge a long slash.','Tap X repeatedly for a combo.','Long holy sword.','Slow, powerful dark gun.'),
              'Diana':('Fireball on whip extension.','Short-range ice shards pierce enemies.','Three drifting petal plumes.','Piercing earth wave follows the ground.','Three arcing petrifying stones.','Sticky poison blob hits repeatedly.','Fast piercing wind shot.','Lightning while spinning the whip.','Homing holy orb; repeated hits.','Eight piercing dark shots burst outward.'),
              'Apollo':('Fire bomb.','Ice orb bursts into eight shards.','Flower leaves a damaging leaf trail.','Five spears rise from the ground.','Six falling stone meteors.','Lingering poison cloud.','Tornado fires wind projectiles.','Lightning orb sticks to its target.','Rain of holy lances.','Large homing dark orb.'),
              'Neptune':('Fire damage reduced by 50%.','Ice damage reduced by 50%.','Slash damage reduced by 50%.','Strike damage reduced by 50%.','Stone damage reduced by 50%.','Poison damage reduced by 50%.','Pierce damage reduced by 50%.','Lightning damage reduced by 50%.','Holy damage reduced by 50%.','Dark damage reduced by 50%.'),
              'Saturn':('Bat shoots fireballs.','Ghost attacks nearby enemies.','Owl shoots when Nathan attacks.','Hawk dives into enemies.','Medusa fires petrifying shots.','Mist attacks enemies behind Nathan.','Fairy shoots while the whip spins.','Electric hawk dives into enemies.','Angel throws knives during spins.','Devil: spin longer for stronger shots.'),
              'Pluto':('Item Crash.','Extra subweapon; excludes Cross.','Subweapon mastery XP +20%.','A shadow mirrors attacks.','Defense grows with Nathan playtime.','Subweapon MP costs reduced by 50%.','Double movement speed.','Attack grows with Nathan playtime.','Invincible; attacks deal no damage.','Skeleton: any hit kills; rare big bone.')}
            effect=descriptions[action][i]
            if action=='Mars':effect+=f'\n{(8,4,10,4,12,8,16,16,32,32)[i]} MP/attack.'
            elif action=='Diana':effect+=f'\n{(32,64,96,16,16,16,128,12,48,32)[i]} MP/use.'
            elif action=='Apollo':effect+=f'\n{(20,20,40,30,60,10,60,80,80,120)[i]} MP/cast.'
            elif action=='Saturn':effect+=f'\n{(4,4,4,4,6,8,8,16,32,4)[i]} MP/attack.'
            elif action=='Neptune':effect+='\n3 MP/sec.'
            elif action=='Jupiter':effect+=f'\n{(4,4,16,4,8,4,4,4,8,8)[i]} MP/sec.'
            elif action=='Pluto' and i!=5:effect+=f'\n{(0,4,4,8,8,0,4,4,20,5)[i]} MP/sec.'

        PAIR_DESCRIPTIONS.append(f'{action} + {attribute}\n{effect}')
# Keep displayed costs and runtime generated tables on the same policy.
TEXT={lang:tuple((name,_balance_description(text)) for name,text in rows) for lang,rows in TEXT.items()}
PAIR_DESCRIPTIONS=[_balance_description(text) for text in PAIR_DESCRIPTIONS]
# The menu shows a pair's cost natively ("MP n" on the description's bottom
# line, like souls and subweapons; 823E4AB0 kind 1), so the text carries no MP
# line. The unit (per second, swing, cast...) is in each Action Card's text.
# Native MP is a whole number: fractional upkeep rounds to nearest, at least 1.
# 0 = no MP shown (Pluto + Manticore). Item Crash's 0 is replaced at runtime
# by the equipped B subweapon's crash cost (nathan_dss_damage.cpp, 823E4AB0).
_MP=re.compile(r'(?:; |\n)(\d+(?:\.\d+)?) MP/\w+\.')
PAIR_MENU_MP=[]
for _i,_text in enumerate(PAIR_DESCRIPTIONS):
    _found=_MP.findall(_text); assert len(_found)<=1,_text
    PAIR_MENU_MP.append(max(1,math.floor(float(_found[0])+.5)) if _found else 0)
    PAIR_DESCRIPTIONS[_i]=_MP.sub(lambda m:'.' if m[0].startswith(';') else '',_text)
    assert 'MP/' not in PAIR_DESCRIPTIONS[_i],PAIR_DESCRIPTIONS[_i]

# ---------------------------------------------------------------- ours
PAIR_MENU_MP = tuple(PAIR_MENU_MP)
PAIR_DESCRIPTIONS = tuple(PAIR_DESCRIPTIONS)


def names(lang):
    """Group 13 of Nathan's text bank: the 20 card names, then the Tackle's."""
    return [n for n, _d in TEXT[lang]] + [TACKLE_TEXT[lang][0]]


def descriptions(lang):
    """Group 14: the 20 card rules, the 100 pair descriptions, then the Tackle's description."""
    return [d for _n, d in TEXT[lang]] + list(PAIR_DESCRIPTIONS) + [TACKLE_TEXT[lang][1]]


def tackle(lang):
    return TACKLE_TEXT[lang]


assert all(len(names(lang)) == TACKLE_NAME_INDEX + 1 and len(descriptions(lang)) == TACKLE_DESCRIPTION_INDEX + 1
           for lang in LANGS)
