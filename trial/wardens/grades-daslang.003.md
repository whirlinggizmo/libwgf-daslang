# Grades: daslang.003

| # | item | grade | seen |
|---|---|---|---|
| 1 | Window 1280x720, resizable, framed, HUD at edges | met | main.das:1955-1958 (size, resizable, EXPAND presentation); update_camera 1717-1730 widens fov for narrow aspects; HUD placed from safe_visible/visible (1470-1486) |
| 2 | Title: name, best, Play/Quit, warden idling and turning | met | title.png: "WARDENS", "BEST: 0:14", Play/Quit, warden large in the middle, sword in hand, pose normal; frame() 2011-2018 turns her at 0.6 rad/s and plays idle |
| 3 | Play fullscreen; Quit ends | met | title_ui 1598-1606: wgf_window_request_fullscreen(true) then start_play; Quit calls wgf_app_quit |
| 4 | Pause keys, Resume/Restart/Title, volume slider saved with best | met | pause.png: panel, three buttons, Volume 80% slider; pressed_pause_key 1237 (Esc, P); save_game 1127 writes "best volume" |
| 5 | Game over screen | met | late.png/crowd.png: Time survived, Level, Enemies defeated, Restart/Title; over_ui 1674-1693 shows "New best time!" when new_best |
| 6 | Ground 40x40 grid, low walls nothing passes | met | shots show grid and low wall; build_world 1841-1858 (wall model scaled 0.25 high, all four sides, corner pillars); player clamped to +-ARENA (1359) |
| 7 | Camera 55 deg from 14 m, smooth; sun and fill | met | 0.9599 rad (55 deg), 14 m offset (1735), follow smoothing 6; directional sun plus directional fill (1820-1829) |
| 8 | Warden from four Adventurer parts on one skeleton | met | build_character 337-345, parts share Animations.glb; title.png/play.png show a whole, correctly posed body (head, body, legs, boots) |
| 9 | Moving: WASD/arrows/stick, 5 m/s, no faster diagonal, faces move | met | read_move 1176-1235 normalises to length<=1; px += mv*5*dt; face=atan2 (1357); move.png shows her running right |
| 10 | Touch stick | met | update_touch 1250-1289 starts the stick on a pressed finger not over a button, read_move adds it, lifting clears stick_id; drawn 1511 |
| 11 | Touch buttons | met | touch_buttons 1566-1587: Pause top right, Switch bottom right only with both weapons, shown after touched; stick ignores them (1264) |
| 12 | Animations Idle/Run/attack/HitRecieve/Death | met | update_warden_animation 1293-1326, clip names with the armature prefix; enemies use run/hit/death (kill_enemy 613); play.png idle vs move.png run poses |
| 13 | Attack from the waist up while moving | met | play_layer_all 309-316 layers the attack from bone "Abdomen" while base runs on (1307-1309); move.png has no attack in it |
| 14 | Blend over 0.2 s | met | play_all fade 0.2, layer 0.2, stop layer 0.2 (296-325); enemy clips also 0.2 |
| 15 | Materials as authored | met | warden keeps glTF materials (colours and shading right in title.png); enemy shader gets base colour, metallic and roughness (416-429, enemy.glsl) |
| 16 | Weapon in right hand following animation | met | Sword.glb a separate part on same skeleton, animated with the others (344, 296-307, 361-372); title.png and move.png show the sword in her hand |
| 17 | Sword 0.8 s, 2 m, 120 deg, 10 dmg | met | sword_strike 643-663 (reach, dot>=0.5 = 120 deg arc, sword_damage 10); cooldown 0.8*attack_scale (1381) |
| 18 | Gun 0.5 s, 12 m, 90 deg, sphere 20 m/s, 6 dmg | met | gun_fire 684-724 (12 m, dot>=0.7071 = 90 deg, nearest, extra shots); fire_bullet 665-682 (20 m/s, 6 dmg, small yellow sphere); first enemy hit ends it (726-755); "glowing" is only a flat colour |
| 19 | Both weapons: last picked held, Q/shoulder switches | met | CARD_GUN sets weapon_held=GUN (981-984); switch_weapon 1002; Q or bumpers 1404 |
| 20 | Health 100, bar above head facing camera | met | play.png/move.png: red bar above her head; health_tag 1549-1564 projects her head position to the screen each frame |
| 21 | Enemies: other outfits, red, running | met | spawn_enemy picks outfits 1-9 and tints red 493-511; crowd.png and move.png show red running figures with all parts, normal poses |
| 22 | Spawning at edge, 2.5 m/s at her, push apart | wrong | edge points out of view (475-537), pushing apart (762-788), but a hit enemy is slowed to 0.3 x speed (815) so it does not walk at 2.5 m/s |
| 23 | Contact 8/s; hp 20 +5/min; Hit/Death; sinking | met | 849-851 (8*touching*armor*dt); enemy_hp_now 489; hit/death clips and sink-then-erase 796-808 |
| 24 | Waves 5, +10 per 30 s, up to 200 | met | wave_cap = min(200, 5+10*int(t/30)) (1424); --enemies holds the cap (570) |
| 25 | Gems: green, spinning, pulled within 3 m, 1 xp | met | spawn_gem 592-605 (green unlit low-poly gem), update_gems spins and pulls at pull=3 (861-893) +1 xp; late.png xp bar shows the 1 gem collected; no gem itself visible |
| 26 | Death bursts: 40 red sparks, additive, 0.6 s, 2000 | met | spark_burst 587-590 (40, red), emitter 1889-1898 (life 0.6, gravity, ADD, max 2000); no sparks visible in the shots |
| 27 | Target ring from own shader | met | zone.glsl mode 0 on world xz, pulse sin(time*2pi); ring radius = sword_reach (1440); thin cyan ring in play.png/move.png |
| 28 | Spawn warnings, fill passed in | met | spawn_one 541-554 and update_spawns 556-568 pass fill as a.w over 1 s; zone.glsl mode 1 fills from the middle; red discs in crowd.png |
| 29 | Hit flash white 0.1 s by own shader | met | hurt_enemy sets flash 0.1 and instance value 1 (630-633); enemy.glsl mixes to white after lighting on the animated model |
| 30 | XP bar along top; level 2 at 5, then +5 each | met | draw_hud 1473-1479; xp_needed=5*level (249) gives 5, 10, 15; late.png bar at 1/5 after one gem, level number at left |
| 31 | Level up: stop, three cards, name/icon/text, inputs | met | simulate 1448-1459 suspends and offers three; level_ui 1644-1672 tiles with icon and text, UI focus gives click/arrows/Enter/pad; no card shot |
| 32 | The cards as spec gives them | met | fill_card 929-954, apply_card 974-1000: +5 damage, x0.85 attack time, +0.5 reach, gun once, one more shot; More bullets only after the gun |
| 33 | Gear: random part of an outfit not worn, swap, bonus | met | pick_gear_card 897-927 titles like "SciFi Legs", equip_part 374-395 swaps and syncs animation, bonuses 989-998 (+10 hp, x0.9 armor, +0.5 speed, +1 pull) |
| 34 | Nine-slice cards and buttons | met | title.png/pause.png/late.png buttons and panel have unstretched corners; style_ui 1535-1544 skins button, panel and tile with borders |
| 35 | HUD: bar, level, time, defeated, fps, gear and weapon icons | met | play.png: bar and level top, Time top left, Defeated and fps top right, four gear icons and sword icon bottom; all screen-space |
| 36 | Sound: five effects, music loops, duck, volume | met | five sounds played (1383, 1398, 854, 882, 1458); music looped, 0.5 on pause (1116); master bus follows the slider (1638) |
| 37 | --enemies and --seed | met | init 1971 reads enemies (cap held), reset_game 1075-1080 seeds the rng; crowd run shows 200 cap taking effect |
