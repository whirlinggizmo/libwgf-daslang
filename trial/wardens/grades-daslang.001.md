# Grades: daslang.001

| # | item | grade | seen |
|---|---|---|---|
| 1 | Window 1280x720, resizable, framed, HUD at edges | met | main.das:1805-1810 (size, resizable, EXPAND presentation); 1428-1437 widens fov in narrow windows; HUD placed from visible/safe-visible rects (1515-1530). |
| 2 | Title: name, best, Play/Quit, warden idling and turning | met | title.png: "WARDENS", "Best: 0:18", Play/Quit on the panel, warden whole with sword in hand, idle; main.das:1988 turns her 0.6 rad/s. |
| 3 | Play goes fullscreen; Quit ends | met | main.das:1642-1648 wgf_window_request_fullscreen(true) and wgf_app_quit(). |
| 4 | Pause: Esc/P, Resume/Restart/Title, volume slider saved with best | met | pause.png shows the panel with the three buttons and a Volume 80% slider; keys at 1973 and 1979, modal cancel for Esc; save_now writes best and volume (266). |
| 5 | Game over: time, level, defeated, new best, Restart/Title | met | late.png/crowd.png show Time survived, Level, Enemies defeated, Restart, Title; "A new best!" label at 1718-1720 when secs > best. |
| 6 | Ground 40x40 grid, low walls nothing passes | met | title.png shows the grid and brick wall; ground.glsl grid; walls 0.3 high at build_arena 1773-1779; position clamped to the arena at 1468. |
| 7 | Camera ~55 deg from 14 m, smooth follow, sun and fill | met | main.das:1447 places the camera at distance 14, pitch 55; follow smoothing 1444; sun at 1844 and fill light at 1849. |
| 8 | Warden from four Adventurer parts on one skeleton | met | build_warden_mesh merges the four parts (310-321); title.png shows a complete, correctly posed warden; play shots show her whole. |
| 9 | Moving: WASD/arrows/stick, 5 m/s, no faster diagonally, faces move | met | read_move 1166-1198 normalises over 1; 1463-1466 uses 5*dt and sets facing; move.png shows her moved right and facing it. dt clamps at 0.05 (1953), so only below 20 fps is she slower. |
| 10 | Touch stick appears at the finger, moves her, stops on lift | met | update_touch 1219-1271: stick origin at the press, added in read_move, cleared when the finger is gone. |
| 11 | Touch buttons: pause top right, switch bottom right; neither moves her | wrong | Buttons are drawn and hit-tested (1205-1213, 1248-1255), but only in the branch `stick_id < 0` (1247), so a tap on pause/switch is ignored while the stick finger is down. |
| 12 | Animations Idle, Run, attack, HitRecieve, Death | met | Clips found by name (379-384) and played for idle/run/attack/hit/death (398-458); move.png and play.png show correct run/idle poses. |
| 13 | Attack from the waist up while moving | met | start_attack_anim 452-454 plays the clip on a layer rooted at "Abdomen" while the base Run continues. |
| 14 | Blends over 0.2 s | wrong | Warden changes use 0.2 (play_base), but enemy changes use 0.1 for HitRecieve (682) and Death (696) and 0.0 for the Run at spawn (538). |
| 15 | Materials as authored, metallic/roughness honoured | met | Warden uses the glTF materials; enemy materials copy base_color, metallic, roughness (479-481) into a PBR shader (enemy.glsl); surfaces vary in the shots. |
| 16 | Weapon in right hand, following it | met | title.png and play shots show the sword at her hand; Sword.glb/Gun.glb merged on the shared skeleton (315-319). |
| 17 | Sword: 0.8 s, 2 m, 120 deg, 10 damage | met | update_weapons 1040-1070: interval 0.8, reach 2.0, cos >= 0.5 (120 deg), dmg_sword 10. |
| 18 | Gun: 0.5 s, 12 m, 90 deg, sphere 20 m/s, 6 damage | met | 1071-1110: 0.5 s, d<=12, cos>=0.7071, bullets 20 m/s (1140), 6 damage on the first hit (1149); glowing yellow sphere unlit. |
| 19 | Both weapons: last picked held, Q/shoulder switches | met | Gun pick sets held=1 (998); switch_weapon on Q or bumpers (1975), rebuilds the model. |
| 20 | Health 100, bar above head facing camera | met | play.png/move.png: red bar over her head following her; ui_health_bar 1617-1629 in screen space; hp 100. |
| 21 | Enemies: other outfits, tinted red, running | met | crowd.png: red-tinted dressed figures running in a crowd (outfits 1-9, tint 496); move.png enemies look correct. |
| 22 | Spawning at edge, 2.5 m/s at her, pushing apart | met | edge_point/request_spawn 546-607 (avoids view when it can); 2.5*dt toward her (716); pairwise push-apart 722-749; crowd.png ring around her. |
| 23 | Contact 8/s; health 20 +5/min; Hit/Death; sinking | met | 762 8*dt on contact; enemy_max_hp 524; hit/death anims 682, 696; sink and release 783-797. |
| 24 | Waves: 5, +10 every 30 s, up to 200 | met | alive_cap 619-624: 5 + 10*int(t/30), min 200; enemies=N holds the cap. |
| 25 | Gems: small, green, spinning; pulled within 3 m; 1 xp | met | drop_gem 826-847 (green cube 0.28x0.42), spin at 894, pull 3.0+bonus at 865, add_xp(1) at 885; no gem is on screen in the shots. |
| 26 | Death bursts: 40 red sparks, falling, additive, 0.6 s, up to 2000 | met | 700 burst of 40; emitter 1894-1904: max 2000, life 0.6, gravity -11, ALPHA_MODE_ADD, red fading to alpha 0. |
| 27 | Target ring: thin, sword reach, pulsing 1 s, own shader | met | ring.glsl: ground coords, pulse sin(time*2pi), radius from `reach` (1485); play.png shows a thin gold ring centred on her. |
| 28 | Spawn warnings: red circle filling over 1 s, own shader | met | warn.glsl with fill passed as fill_color.x (634); 1 s timer (633-640). title-crowd.png shows stray red warning marks at the horizon, because spawning also runs on the title screen (1995). |
| 29 | Hit flash: white 0.1 s, animating, own shader | met | flash=0.1 sets instance value 1 (679-680); enemy.glsl mixes lit colour to white on the animated, lit enemy. |
| 30 | XP bar along the top; level 2 at 5, +5 each | met | play shots/late.png: green bar along the top with LV; level_need = 5*level (850). |
| 31 | Level up: stop play, three cards, click/tap/arrows/gamepad | met | begin_levelup 952-987 suspends the loop and picks three; ui_levelup tiles with icon, name, text, focus set; no shot shows one. |
| 32 | The five cards as spec | met | apply_card 989-1015: +5 blade, 0.85^n interval for all weapons, +0.5 reach, gun once, one more bullet at next nearest. |
| 33 | Gear: random part of another outfit, swapped without a jump, bonus | met | make_gear_card 937-950; named like "Witch Head"; swap via a pending model with wgf_model_sync_animation (357); bonuses 1004-1013. |
| 34 | Cards and buttons nine-sliced from panel.png/button.png | met | title.png and pause.png: textured panel and buttons with intact corners; skins with 14-16 px borders (1595-1604). |
| 35 | HUD: xp bar and level, time, defeated and fps, gear and weapon icons | met | play.png: LV, Time, Defeated, fps, four gear icons and the sword icon; drawn in screen space (1514-1549). |
| 36 | Sound: five effects, music looping, ducked to half, volume | met | 1056, 1100, 815, 881, 955 play the five sounds; music looped on its bus and ducked to 0.5 in pause (2009-2013); master volume 1940. |
| 37 | --enemies=N and --seed=N | met | 1822-1823 read the options; rng reseeded at every start (1319); cap held at N (619-622). |

met 35, wrong 2, missing 0, can't tell 0
