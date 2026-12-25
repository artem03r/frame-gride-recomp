"""Clean-room English translations for Frame Gride (T34201M V4.000) TALK.TDT entries.

Keyed strictly by ASCII entry key from the TALK.TDT index table (zero copyrighted
Japanese bytes stored in the repository).

Batch 1 (76 / 388 entries):
  - STORY_OP_00..04, STORY_ED_00..03 (9)
  - DLG_*, ETC_*, DP2_* (17)
  - KNIGHT_CARD_* (22)
  - situmon00..09 + choices (28)
"""
from __future__ import annotations

EN_ENTRIES: dict[str, str] = {
    # --- Opening Story (000..004) ---
    "STORY_OP_00": (
        "The Ancient Empire of Kult\n"
        "Seven fiefs, seven Electors,\n"
        "and the Emperor who ruled them\n"
        "now stood at the brink of war."
    ),
    "STORY_OP_01": (
        "Imperial Year 700, Month of the Lion.\n"
        "When Emperor Regilio Credulus died,\n"
        "one Elector, Margrave Zolt,\n"
        "raised the banner of rebellion\n"
        "with his nine knightly orders\n"
        "against the remaining Electors."
    ),
    "STORY_OP_02": (
        "Armed with a relic superweapon\n"
        "unearthed from ancient ruins,\n"
        "Zolt and his nine knights\n"
        "engulfed the Empire in flame.\n"
        "Five of the Electors fell\n"
        "one after another."
    ),
    "STORY_OP_03": (
        "The lone surviving Elector,\n"
        "Archbishop Mirange, fought on\n"
        "with his loyal retainers,\n"
        "though illness drained his life.\n"
        "Sensing the end draw near,\n"
        "he summoned a lone youth\n"
        "to carry his final hope."
    ),
    "STORY_OP_04": (
        "I grant you the title of Knight.\n"
        "Follow the light and wield\n"
        "your blade beside the\n"
        "armored giant of legend."
    ),

    # --- Ending Story (005..008) ---
    "STORY_ED_00": (
        "The Felbelk Rebellion.\n"
        "So history named the war\n"
        "brought to an end by one knight\n"
        "and his armored giant."
    ),
    "STORY_ED_01": (
        "The ruin left behind was vast,\n"
        "yet the people endured,\n"
        "and their strength remained."
    ),
    "STORY_ED_02": (
        "The long age of the Electors\n"
        "came to a quiet close.\n"
        "As the realm turned toward\n"
        "a new era, that lone knight\n"
        "was nowhere to be found."
    ),
    "STORY_ED_03": (
        "None ever saw him again\n"
        "within the borders of Kult,\n"
        "yet the tale forged by his blade\n"
        "would never fade from memory."
    ),

    # --- Personality Quiz (009..036) ---
    "situmon00": (
        "We are the weavers of destiny.\n"
        "You who would be a knight,\n"
        "answer our questions and claim\n"
        "the power worthy of your spirit."
    ),
    "situmon01": "What plume adorns your helm?",
    "situmon01_00": "Night-seeing owl feather",
    "situmon01_01": "Hunting eagle feather",
    "situmon01_02": "Graceful swan feather",
    "situmon02": "Which crest do you desire?",
    "situmon02_00": "White-winged pegasus",
    "situmon02_01": "Reborn phoenix",
    "situmon02_02": "Iron-scaled dragon",
    "situmon03": "What strength do you seek?",
    "situmon03_00": "Power to conquer trials",
    "situmon03_01": "Power to shield the weak",
    "situmon03_02": "Power to banish calamity",
    "situmon04": "Which steed for the joust?",
    "situmon04_00": "A swift white charger",
    "situmon04_01": "A fearless black warhorse",
    "situmon04_02": "A sure-footed grey mount",
    "situmon05": (
        "The spear that pierces all,\n"
        "or the shield none can break.\n"
        "Which prize do you claim?"
    ),
    "situmon05_00": "The all-piercing spear",
    "situmon05_01": "The unbreakable shield",
    "situmon05_02": "An ordinary blade",
    "situmon06": "What is vital for the hunt?",
    "situmon06_00": "A net to snare many prey",
    "situmon06_01": "A bow for one lethal shot",
    "situmon06_02": "A quiver full of arrows",
    "situmon07": "Inscribe the day of your birth.",
    "situmon08": (
        "The gate of fate stands open.\n"
        "May a new legend rise here.\n"
        "We shall record your name\n"
        "and that of your armored giant."
    ),
    "situmon09": (
        "Newly born knight,\n"
        "may fortune in battle\n"
        "ever walk at your side."
    ),

    # --- Knight Cards (349..370) ---
    "KNIGHT_CARD_00": (
        "Knight of the Axe\n"
        "Otrant\n"
        "1st Heavy Order Cmdr\n"
        "Ex-bandit who stops at\n"
        "nothing to claim victory."
    ),
    "KNIGHT_CARD_01": (
        "Knight of the Shield\n"
        "Udolpho\n"
        "2nd Heavy Order Cmdr\n"
        "Gifted young knight who\n"
        "fights for true justice."
    ),
    "KNIGHT_CARD_02": (
        "Knight of Midnight\n"
        "Ludral\n"
        "1st Armor Order Cmdr\n"
        "Bold, fearless warrior\n"
        "raised on the open plains."
    ),
    "KNIGHT_CARD_03": (
        "Knight of Dawn\n"
        "Gordova\n"
        "2nd Armor Order Cmdr\n"
        "Elder Margrave loyalist\n"
        "of noble knightly blood."
    ),
    "KNIGHT_CARD_04": (
        "Knight of Dusk\n"
        "Racine\n"
        "3rd Armor Order Cmdr\n"
        "Calm, composed former\n"
        "noble of the Archdiocese."
    ),
    "KNIGHT_CARD_05": (
        "Knight of Roses\n"
        "Lucilius\n"
        "2nd Mech Order Cmdr\n"
        "Fair-faced gentleman of\n"
        "cold and ruthless nature."
    ),
    "KNIGHT_CARD_06": (
        "Knight of the Sword\n"
        "Valentine\n"
        "1st Mech Order Cmdr\n"
        "True heir of the Margrave\n"
        "who bears the new empire."
    ),
    "KNIGHT_CARD_07": (
        "Knight of Orchids\n"
        "Chroneia\n"
        "3rd Mech Order Cmdr\n"
        "Gale-swift maiden sworn\n"
        "to serve the Margrave."
    ),
    "KNIGHT_CARD_08": (
        "Knight of Lotus\n"
        "Balaelk\n"
        "4th Mech Order Cmdr\n"
        "Showman who dictates the\n"
        "tempo of every duel."
    ),
    "KNIGHT_CARD_09": (
        "Weapon of Chaos\n"
        "Sidranel\n"
        "Rebel Elector\n"
        "Sorrowful sovereign now\n"
        "consumed by dark chaos."
    ),
    "KNIGHT_CARD_10": (
        "Hero of the Past\n"
        "Former knight decorated\n"
        "with countless honors\n"
        "in wars of bygone days."
    ),
    "KNIGHT_CARD_11": (
        "Masterless Champion\n"
        "A mighty fighter who lost\n"
        "his cause and now seeks\n"
        "a worthy foe to face."
    ),
    "KNIGHT_CARD_12": (
        "Ambitious Knight\n"
        "Seizing rebellion as a\n"
        "chance to rise, headed\n"
        "straight for the front."
    ),
    "KNIGHT_CARD_13": (
        "Battlefield Raider\n"
        "Pilots ownerless frames\n"
        "salvaged in battle, and\n"
        "plunders the common folk."
    ),
    "KNIGHT_CARD_14": (
        "Newly Forged Knight\n"
        "Elevated from squire to\n"
        "bolster orders battered\n"
        "by endless warfare."
    ),
    "KNIGHT_CARD_CLASS_00": "Class  Main Frame",
    "KNIGHT_CARD_CLASS_01": "Class  Light Frame",
    "KNIGHT_CARD_CLASS_02": "Class  Heavy Frame",
    "KNIGHT_CARD_ELEM_00": "Attr  Fire",
    "KNIGHT_CARD_ELEM_01": "Attr  Water",
    "KNIGHT_CARD_ELEM_02": "Attr  Wind",
    "KNIGHT_CARD_ELEM_03": "Attr  Earth",

    # --- System & Dialogs (371..387) ---
    "DLG_WARN_EQUIP": "Cannot sortie: Frame\ngear is incomplete.",
    "DLG_WARN_LF": "Cannot sortie: Frame\nLF is too low.",
    "DLG_WARN_EQUIP_1P": "Player 1\nCannot sortie: Frame\ngear is incomplete.",
    "DLG_WARN_LF_1P": "Player 1\nCannot sortie: Frame\nLF is too low.",
    "DLG_WARN_EQUIP_2P": "Player 2\nCannot sortie: Frame\ngear is incomplete.",
    "DLG_WARN_LF_2P": "Player 2\nCannot sortie: Frame\nLF is too low.",
    "DLG_WARN_SAVE_EQ": "Cannot save while Frame\ngear is incomplete.",
    "DLG_WARN_SAVE_LF": "Cannot save while Frame\nLF is too low.",
    "DLG_GAME_END": "Exit the game?",
    "DLG_MAKE_PARTS_01": "Synthesize this part?",
    "DLG_MAKE_PARTS_02": "You already own this part.\nSynthesize another?",
    "DLG_MAKE_PARTS_03": "You already own this part.",
    "DLG_MAKE_SQUIRE_01": "Synthesize this squire?",
    "DLG_MAKE_SQUIRE_02": "You already own this squire.\nSynthesize another?",
    "DLG_MAKE_COMPLETE": "Synthesis complete.",
    "ETC_GENERAL_PARAM": "Total Stats",
    "DP2_REGIST": (
        "Online play requires DreamPassport\n"
        "registration and is disabled in\n"
        "this native PC port."
    ),

    # --- Batch 2: Frames, Heads, Cores, Arms, Legs, Guns, Blades, Cannons (037..204) ---
    "FRAME_N_NAME_00": "Main Frame",
    "FRAME_N_INFO_00": "Standard balanced frame\nready for any situation.",
    "FRAME_H_NAME_00": "Heavy Frame",
    "FRAME_H_INFO_00": "Heavy-duty frame built for\nhigh stability and power.",
    "FRAME_L_NAME_00": "Light Frame",
    "FRAME_L_INFO_00": "Agile frame tuned for\nsuperior ground speed.",

    "HEAD_N_NAME_00": "Sharp Knife",
    "HEAD_N_INFO_00": "Lightly armored head\nholding generous LF.",
    "HEAD_N_NAME_01": "Knight Masquerade",
    "HEAD_N_INFO_01": "Well-balanced head\nacross all parameters.",
    "HEAD_N_NAME_02": "Satan Helm",
    "HEAD_N_INFO_02": "Demon-visage head that\ntargets core frames only.",
    "HEAD_N_NAME_03": "Bolt Head",
    "HEAD_N_INFO_03": "Composite-plated head\nwith reinforced defense.",
    "HEAD_N_NAME_04": "Sword Collar",
    "HEAD_N_INFO_04": "Protruding horns boost\nsensor tracking range.",
    "HEAD_H_NAME_00": "Rondel Knife",
    "HEAD_H_INFO_00": "Enchanted crest that\nbreaks enemy lock-on.",
    "HEAD_H_NAME_01": "Goliath",
    "HEAD_H_INFO_01": "Named for a giant with\nunrivaled durability.",
    "HEAD_H_NAME_02": "Pyres Helm",
    "HEAD_H_INFO_02": "Eastern helm prized for\nhigh FP and LF reserves.",
    "HEAD_H_NAME_03": "Minotaur Horn",
    "HEAD_H_INFO_03": "Standard head engineered\nfor heavy-class frames.",
    "HEAD_H_NAME_04": "Spine Urchin",
    "HEAD_H_INFO_04": "Five horns deliver peak\nsensor lock capability.",
    "HEAD_L_NAME_00": "Harle Tiara",
    "HEAD_L_INFO_00": "Graceful crest boasting\nexcellent sensor acuity.",
    "HEAD_L_NAME_01": "Rose Crown",
    "HEAD_L_INFO_01": "Raises max LF and serves\nas a ceremonial crown.",
    "HEAD_L_NAME_02": "Ridge Gorget",
    "HEAD_L_INFO_02": "Locks onto foes across\na wide scanning arc.",
    "HEAD_L_NAME_03": "Wing Helm",
    "HEAD_L_INFO_03": "Reinforced head crafted\nfor close-range duels.",
    "HEAD_L_NAME_04": "Lydia Crest",
    "HEAD_L_INFO_04": "Strong all-around head\nled by high LF capacity.",

    "CORE_N_NAME_00": "Rondel Chest",
    "CORE_N_INFO_00": "Boosts equip FP to bear\nharsh combat conditions.",
    "CORE_N_NAME_01": "Grand Guard",
    "CORE_N_INFO_01": "Dependable core with no\nglaring weaknesses.",
    "CORE_N_NAME_02": "Demon Scale",
    "CORE_N_INFO_02": "Converts incoming hits\ninto usable FP energy.",
    "CORE_N_NAME_03": "Petal Plate",
    "CORE_N_INFO_03": "Custom reinforced plate\nforged for royal guards.",
    "CORE_N_NAME_04": "Fin Armor",
    "CORE_N_INFO_04": "Houses a high-output\ninternal energy core.",
    "CORE_H_NAME_00": "Triple Dagger",
    "CORE_H_INFO_00": "Surprisingly balanced\narmor for a heavy frame.",
    "CORE_H_NAME_01": "Pot Belly",
    "CORE_H_INFO_01": "Bulky chestplate with\ntop-tier EN recovery.",
    "CORE_H_NAME_02": "Beetle Armor",
    "CORE_H_INFO_02": "Beetle-shaped core tuned\nfor strong flight lift.",
    "CORE_H_NAME_03": "Charleina",
    "CORE_H_INFO_03": "Modeled on knight mail\nwith ironclad defense.",
    "CORE_H_NAME_04": "Anchor Blade",
    "CORE_H_INFO_04": "Three jutting blades\ndeflect incoming blows.",
    "CORE_L_NAME_00": "Carnet Leather",
    "CORE_L_INFO_00": "Allows swift recovery\nwhen landing from flight.",
    "CORE_L_NAME_01": "Retina Lattice",
    "CORE_L_INFO_01": "Ornate chest armor with\nsuperior EN recovery.",
    "CORE_L_NAME_02": "Buster Strall",
    "CORE_L_INFO_02": "Benchmark core designed\nfor light-class frames.",
    "CORE_L_NAME_03": "Uruk Heart",
    "CORE_L_INFO_03": "Armor pushed to the very\nlimit of light framing.",
    "CORE_L_NAME_04": "Georgis Armor",
    "CORE_L_INFO_04": "Achieves the fastest air\nspeed of any chestplate.",

    "ARM_N_NAME_00": "Sword Dance",
    "ARM_N_INFO_00": "Rivals heavy-class arms\nin raw strike power.",
    "ARM_N_NAME_01": "Manifare",
    "ARM_N_INFO_01": "Reliable arms favored by\nmany veteran knights.",
    "ARM_N_NAME_02": "Aon Arm",
    "ARM_N_INFO_02": "Raises durability while\nkeeping solid balance.",
    "ARM_N_NAME_03": "Green Caterpillar",
    "ARM_N_INFO_03": "Cursed arms that drain\nLF from struck foes.",
    "ARM_N_NAME_04": "Wing Coater",
    "ARM_N_INFO_04": "Engineered specifically\nto maximize equip FP.",
    "ARM_H_NAME_00": "Twin Pilum",
    "ARM_H_INFO_00": "Fiend-winged arms with\noverwhelming strike force.",
    "ARM_H_NAME_01": "Tread Cannon",
    "ARM_H_INFO_01": "Brings out steady heavy\nperformance in combat.",
    "ARM_H_NAME_02": "Diamond Keen",
    "ARM_H_INFO_02": "Stripped of trim to mount\nextra armor plating.",
    "ARM_H_NAME_03": "Wheel Pauldron",
    "ARM_H_INFO_03": "Strikes infuse magic to\nrestore armor defense.",
    "ARM_H_NAME_04": "Pole Clad",
    "ARM_H_INFO_04": "Heavy gauntlets excelling\nin FP and break defense.",
    "ARM_L_NAME_00": "Rumero Hisar",
    "ARM_L_INFO_00": "Developed as the baseline\nfor all light-class arms.",
    "ARM_L_NAME_01": "Rafflesia Balt",
    "ARM_L_INFO_01": "High break resistance and\npractical field utility.",
    "ARM_L_NAME_02": "Fatsia Glove",
    "ARM_L_INFO_02": "Tuned for high offense to\ndrive back aggressors.",
    "ARM_L_NAME_03": "Bloom Vambrace",
    "ARM_L_INFO_03": "Impacts scatter incoming\nenemy attack energy.",
    "ARM_L_NAME_04": "Tri-Bind",
    "ARM_L_INFO_04": "Built to extend active\noperating time in combat.",

    "LEG_N_NAME_00": "Brick Spur",
    "LEG_N_INFO_00": "Western shock-absorbing\nleg design.",
    "LEG_N_NAME_01": "Falcross",
    "LEG_N_INFO_01": "Flawless balance suited\nto any battlefield role.",
    "LEG_N_NAME_02": "Astor Heel",
    "LEG_N_INFO_02": "Legs focused entirely on\nmaximum durability.",
    "LEG_N_NAME_03": "Aslosis Quise",
    "LEG_N_INFO_03": "Born as a testbed for\nrapid turning agility.",
    "LEG_N_NAME_04": "Sword Shin",
    "LEG_N_INFO_04": "Legs excelling at brisk\nground movement speed.",
    "LEG_H_NAME_00": "Scale Tasset",
    "LEG_H_INFO_00": "Channels spare mana while\nwalking to restore LF.",
    "LEG_H_NAME_01": "Lotus Blue",
    "LEG_H_INFO_01": "Time-tested standard legs\nfor heavy-class frames.",
    "LEG_H_NAME_02": "Barrel Greave",
    "LEG_H_INFO_02": "Thickly layered plating\nbuilt through many wars.",
    "LEG_H_NAME_03": "Venison",
    "LEG_H_INFO_03": "Boasts ox-like strength\nand rock-solid stability.",
    "LEG_H_NAME_04": "Tiger Lily",
    "LEG_H_INFO_04": "Carries heavy gear across\nthe field with ease.",
    "LEG_L_NAME_00": "Altena Skirt",
    "LEG_L_INFO_00": "Blazing footwork enables\nrapid follow-up strikes.",
    "LEG_L_NAME_01": "Remiel Garter",
    "LEG_L_INFO_01": "Assault-focused legs with\nenhanced dashing speed.",
    "LEG_L_NAME_02": "Knight Glory",
    "LEG_L_INFO_02": "Far more durable than any\nother light-class legs.",
    "LEG_L_NAME_03": "Gray Strike",
    "LEG_L_INFO_03": "Reinforces stability, the\nweak spot of light legs.",
    "LEG_L_NAME_04": "Nestranza",
    "LEG_L_INFO_04": "Draws out balanced traits\nacross light-class builds.",

    "GUN_NAME_00": "Schiavona",
    "GUN_INFO_00": "Standard rapid-fire gun\nwith steady output.",
    "GUN_NAME_01": "Soul Strike",
    "GUN_INFO_01": "Single-shot firearm that\nfires heavy high-power rounds.",
    "GUN_NAME_02": "Destruct Steer",
    "GUN_INFO_02": "Splits fired shots inside\nthe barrel into a spread.",
    "GUN_NAME_03": "Knight Crusher",
    "GUN_INFO_03": "Close-range gun firing\nresonant shockwave blasts.",
    "GUN_NAME_04": "Falcon Arrow",
    "GUN_INFO_04": "Sniper weapon boasting\nthe longest firing range.",
    "GUN_NAME_05": "Fliccer",
    "GUN_INFO_05": "Rapidly launches massive\nshells in a wide spread.",
    "GUN_NAME_06": "Royal Spear",
    "GUN_INFO_06": "Discharges heavy energy\nbolts in parallel volleys.",
    "GUN_NAME_07": "Long Kroym",
    "GUN_INFO_07": "Prioritizes explosive\nbombs over normal rounds.",

    "KEN_NAME_00": "Balmung",
    "KEN_INFO_00": "Strong magic output and\nreliable melee strikes.",
    "KEN_NAME_01": "Laevatein",
    "KEN_INFO_01": "Radiant blade that cleaves\nwith overwhelming force.",
    "KEN_NAME_02": "Excalibur",
    "KEN_INFO_02": "Slender blade unleashing\npotent arcane energy.",
    "KEN_NAME_03": "Durandal",
    "KEN_INFO_03": "Crescent sword effective\nat both close and mid range.",
    "KEN_NAME_04": "Mjolnir",
    "KEN_INFO_04": "Uses sheer hammer weight\nto crush targets flat.",
    "KEN_NAME_05": "Gullveig",
    "KEN_INFO_05": "Axe capable of both deep\nthrusts and wide slashes.",
    "KEN_NAME_06": "Answerer",
    "KEN_INFO_06": "Dark heavy blade that cuts\ndown approaching foes.",
    "KEN_NAME_07": "Rune Mace",
    "KEN_INFO_07": "Magic-focused mace made\nfor explosive blast strikes.",

    "CAN_NAME_00": "Exodus Gate",
    "CAN_INFO_00": "Opens a void gate that\ndrags foes straight inside.",
    "CAN_NAME_01": "Gungnir Charge",
    "CAN_INFO_01": "Launches a spear of light\nthat flies straight ahead.",
    "CAN_NAME_02": "Holy Ray",
    "CAN_INFO_02": "Calls sacred lightning to\npass judgment on enemies.",
    "CAN_NAME_03": "Dragonic Meteor",
    "CAN_INFO_03": "Summons a dragon to seek\nfoes with shock blasts.",
    "CAN_NAME_04": "Elemental Song",
    "CAN_INFO_04": "Fires radial spirits that\nhome in on enemy targets.",

    # --- Batch 3: Cannons 05-07, Shields, Stones, Squires, Materials (205..348) ---
    "CAN_NAME_05": "Elder Rune",
    "CAN_INFO_05": "Weaves a sacred barrier\nthat cancels enemy hits.",
    "CAN_NAME_06": "Flame Bird",
    "CAN_INFO_06": "Launched spirit dives\nstraight onto the foe.",
    "CAN_NAME_07": "Solomon Robe",
    "CAN_INFO_07": "Wraps frame in blue light\nto crush foes on impact.",

    "TATE_NAME_00": "Flame Leaf",
    "TATE_INFO_00": "Versatile shield blocking\nboth physical and magic.",
    "TATE_NAME_01": "Ether Guard",
    "TATE_INFO_01": "Shield offering strong\ndefense against magic.",
    "TATE_NAME_02": "Cross Shield",
    "TATE_INFO_02": "Cross-braced armor built\nto endure long campaigns.",
    "TATE_NAME_03": "Gothic Plant",
    "TATE_INFO_03": "Large shield excelling\nat physical deflection.",
    "TATE_NAME_04": "Metal Blood",
    "TATE_INFO_04": "Balanced shield suited to\nboth offense and defense.",
    "TATE_NAME_05": "Lutheran Shield",
    "TATE_INFO_05": "Solid guard that also\nadds light attack power.",
    "TATE_NAME_06": "Spontoon",
    "TATE_INFO_06": "Delivers strong offensive\nand defensive close play.",
    "TATE_NAME_07": "Lansole",
    "TATE_INFO_07": "Aggressive shield tuned\nfor striking over defense.",

    "MANI_NAME_00": "Fire Stone",
    "MANI_INFO_00": "Grants Fire attribute and\nboosts attack power.",
    "MANI_NAME_01": "Aqua Stone",
    "MANI_INFO_01": "Grants Water attribute\nand increases FP.",
    "MANI_NAME_02": "Wind Stone",
    "MANI_INFO_02": "Grants Wind attribute and\nextends flight duration.",
    "MANI_NAME_03": "Earth Stone",
    "MANI_INFO_03": "Grants Earth attribute\nand boosts durability.",
    "MANI_NAME_04": "Smash Stone",
    "MANI_INFO_04": "Increases attack power.",
    "MANI_NAME_05": "Protect Stone",
    "MANI_INFO_05": "Raises armor and shield\ndurability.",
    "MANI_NAME_06": "Bless Stone",
    "MANI_INFO_06": "Increases equip FP.",
    "MANI_NAME_07": "Heavy Stone",
    "MANI_INFO_07": "Improves frame stability.",
    "MANI_NAME_08": "Detect Stone",
    "MANI_INFO_08": "Enhances sensor tracking.",
    "MANI_NAME_09": "Ether Stone",
    "MANI_INFO_09": "Speeds up reload gauge\nrecovery.",
    "MANI_NAME_10": "Haste Stone",
    "MANI_INFO_10": "Increases dash movement\nspeed.",
    "MANI_NAME_11": "Frame Stone",
    "MANI_INFO_11": "Raises core frame armor\ndurability.",
    "MANI_NAME_12": "Force Stone",
    "MANI_INFO_12": "Increases max LF.",
    "MANI_NAME_13": "Geas Stone",
    "MANI_INFO_13": "Prevents power penalty on\noff-element squires.",
    "MANI_NAME_14": "Grant Stone",
    "MANI_INFO_14": "Boosts squire attack\npower.",
    "MANI_NAME_15": "Shield Stone",
    "MANI_INFO_15": "Boosts squire defense\npower.",

    "SQU_NAME_00": "Virks",
    "SQU_NAME_01": "Valros",
    "SQU_NAME_02": "Encerea",
    "SQU_NAME_03": "Enminia",
    "SQU_NAME_04": "Anclay",
    "SQU_NAME_05": "Iol",
    "SQU_NAME_06": "Dorgan",
    "SQU_NAME_07": "Dolrow",
    "SQU_NAME_08": "Hamlinica",
    "SQU_NAME_09": "Haresnia",
    "SQU_NAME_10": "Haitore",
    "SQU_NAME_11": "Hirent",
    "SQU_NAME_12": "Melcourt",
    "SQU_NAME_13": "Mekiaril",
    "SQU_NAME_14": "Meshnos",
    "SQU_NAME_15": "Melink",
    "SQU_NAME_16": "Elchris",
    "SQU_NAME_17": "Bolnite",
    "SQU_NAME_18": "Restit",
    "SQU_NAME_19": "Vivianite",
    "SQU_NAME_20": "Larlgaha",
    "SQU_NAME_21": "Cupiclus",
    "SQU_NAME_22": "Jistbald",
    "SQU_NAME_23": "Gabimorel",
    "SQU_NAME_24": "Kuvulwu",
    "SQU_NAME_25": "Amdailas",
    "SQU_NAME_26": "Milnark",
    "SQU_NAME_27": "Rishgil",
    "SQU_NAME_28": "Amgaral",
    "SQU_NAME_29": "Rishnisk",
    "SQU_NAME_30": "Larlaray",
    "SQU_NAME_31": "Jistirer",

    "SQU_INFO_00": "Drifts toward nearby foes\nand self-destructs.",
    "SQU_INFO_01": "Hovers while firing ice\nbolts in four directions.",
    "SQU_INFO_02": "Thick armor absorbs hits\ndespite modest LF.",
    "SQU_INFO_03": "Sturdy unit attacking\nwith small whirlwinds.",
    "SQU_INFO_04": "Races overhead and snipes\nenemies from range.",
    "SQU_INFO_05": "Stays close and strikes\napproaching enemies.",
    "SQU_INFO_06": "Ground shockwaves stagger\nnearby opponents.",
    "SQU_INFO_07": "Deploys ahead to project\na fiery barrier.",
    "SQU_INFO_08": "Slowly closes in and\nreleases flame bombs.",
    "SQU_INFO_09": "Wide light wave deflects\nsmall enemy bullets.",
    "SQU_INFO_10": "Launches wind blades that\nchase enemy targets.",
    "SQU_INFO_11": "Fast stone barrage targets\nweakened enemies first.",
    "SQU_INFO_12": "Leaps around firing rapid\nflaming projectiles.",
    "SQU_INFO_13": "Sturdy armor firing icy\nexplosive charges.",
    "SQU_INFO_14": "Hit-and-run attacker using\narcing projectiles.",
    "SQU_INFO_15": "Triggers tremors to\nstagger nearby enemies.",
    "SQU_INFO_16": "Flame waves paired with\npiercing arm strikes.",
    "SQU_INFO_17": "Harasses foes with ice\nbolts and heavy fists.",
    "SQU_INFO_18": "Slices targets with wind\nrings and dual blades.",
    "SQU_INFO_19": "Nimble runner launching\nhoming explosives.",
    "SQU_INFO_20": "Pins foes with beams then\nrushes with twin swords.",
    "SQU_INFO_21": "Long-range support unit\ncovering from afar.",
    "SQU_INFO_22": "Traps foes with wind rings\nthen finishes with scythes.",
    "SQU_INFO_23": "Guards the front and\nsometimes charges ahead.",
    "SQU_INFO_24": "Hovers above and fires\nbeams at close foes.",
    "SQU_INFO_25": "Heavy plating steadily\nmarches onto the enemy.",
    "SQU_INFO_26": "Sprints past laying\nhoming explosive mines.",
    "SQU_INFO_27": "Strong ground waves keep\nenemies pushed back.",
    "SQU_INFO_28": "Earthquakes topple nearby\nstanding opponents.",
    "SQU_INFO_29": "Spread shots and heavy\nshockwaves overwhelm foes.",
    "SQU_INFO_30": "Ice bombs combined with\nhoming shards of frost.",
    "SQU_INFO_31": "Explosive rounds paired\nwith crushing scythe arms.",

    "MAT_NAME_00": "Exinite",
    "MAT_NAME_01": "Marl",
    "MAT_NAME_02": "Litia",
    "MAT_NAME_03": "Barite",
    "MAT_NAME_04": "Cristobal",
    "MAT_NAME_05": "Ferrum",
    "MAT_NAME_06": "Phylohite",
    "MAT_NAME_07": "Chromtite",
    "MAT_NAME_08": "Bascroa",
    "MAT_NAME_09": "Angalt",
    "MAT_NAME_10": "Lamd",
    "MAT_NAME_11": "Mithril",
    "MAT_NAME_12": "Orichalcum",

    "MAT_INFO_00": "Gemstone worn as jewelry\nby nobles and merchants.",
    "MAT_INFO_01": "Very common stone used\nwidely as currency.",
    "MAT_INFO_02": "Hard material easily\nshaped using magic.",
    "MAT_INFO_03": "Brilliant stone minted\ninto high-value coins.",
    "MAT_INFO_04": "Widely prized stone for\nmagical catalysis.",
    "MAT_INFO_05": "Gem said to soothe both\nbody and mind.",
    "MAT_INFO_06": "Popular stone worn as a\ncharm for good fortune.",
    "MAT_INFO_07": "Primary mineral found\nthroughout the Empire.",
    "MAT_INFO_08": "Rare stone born of lost\nancient technology.",
    "MAT_INFO_09": "Rare stone said to appear\nonly on the frontier.",
    "MAT_INFO_10": "Mana-storing ore that is\nextremely hard to find.",
    "MAT_INFO_11": "Rare ore sleeping deep\nbeneath the earth.",
    "MAT_INFO_12": "Most potent magical ore,\nknown only in legend.",
}
