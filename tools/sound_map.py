"""Que sonido ocupa el lugar de cada sonido de Vindicta. (patron del destino, grupos en orden, ganancia extra en dB)
Lo que no figura (disparo, recarga, pasos, bucles de la estaca, mira) queda con el sonido original."""
import re
V = 'vo/sniper/snip_'; S = 'weapons/hero/sniper/'; J = 'abilities/deadpack/deadpack_'; M = 'mezcla/'
MAP = [
  # 1: arpon (la estaca)
  (r'vindicta_stake_cast', [S+'mkg_shrapnel_fire', S+'shrapnel_fire'], 0), (r'vindicta_stake_explosion', [S+'concussive_grenade'], 0),
  # 2: mochila cohete
  (r'vindicta_flight_cast', [M+'despegue'], 1), (r'vindicta_flight_loop', [J+'rocketeer_launching_lp'], 0), (r'vindicta_flight_expire', [M+'apagado'], 0),
  # 3: cohete guiado (el cuervo)
  (r'vindicta_familiar_cast', [J+'salvo_fire_rocket'], 1), (r'vindicta_crow_familiar_cast', [J+'salvo_cast'], 0), (r'vindicta_familiar_proj_lp', [J+'chimera_travel_lp'], 0), (r'vindicta_familiar_hit', [J+'salvo_hit'], 0), (r'vindicta_familiar_proj_expire', [J+'chimera_explode'], -2),
  # 4: Assassinate
  (r'vindicta_assassinate_fire', [S+'sniper_assassinate'], 0), (r'vindicta_assassinate_scope_in', [S+'sniper_assassinate_load'], 0), (r'target_impact_pop', [S+'assasinate_damage'], 0),
  # esfuerzo y dolor
  (r'effort_melee', [V+'attack', V+'lasthit'], -1), (r'effort_', [V+'pain'], -7), (r'pain_death', [V+'death'], 0), (r'pain_low_health', [V+'underattack', V+'anger'], 0), (r'pain_', [V+'pain'], 0),
  # avisos cortos
  (r'ping_thank|_thanks', [V+'thanks'], 0), (r'affermative|good_job|good_game|congrats|post_game', [V+'happy', V+'laugh', V+'win'], 0), (r'negative|nevermind|no_teamfight|ignore|sorry', [V+'deny'], 0), (r'(not|almost)_ready', [V+'notyet', V+'nomana'], 0),
  (r'careful|danger|under_attack|need_|_help|avatar|behind_us|_low_health|defend|check_on|over_extend|watch_out|retreat', [V+'underattack', V+'anger', V+'move'], 0), (r'ping_.*(on_way|going|headed|heading|leaving|lets_go|meet|push|farm|back_soon|flank|gank|with_|take_mid|together|follow)', [V+'move'], 0), (r'ping_attack|ping_see|flying|enemy_', [V+'attack'], 0), (r'ult_ready', [V+'ability_assass'], 0), (r'shop|purchase|buys|item|ap_reminder', [V+'purch', V+'inthebag'], 0), (r'dead|respawn', [V+'respawn'], 0), (r'heal', [V+'regen', V+'bottle'], 0), (r'use_ability1', [V+'ability_shrapnel'], 0), (r'use_ability4', [V+'ability_assass'], 0), (r'/ping/', [V+'move', V+'attack'], 0),
  # habilidades en voz
  (r'upgrade_power', [V+'level', V+'scepter'], 0), (r'power1', [V+'ability_shrapnel'], 0), (r'power2', [V+'haste', V+'blink', V+'invis'], 0), (r'power3', [V+'cast', V+'attack'], 0), (r'power4|snipe|bespoke', [V+'ability_assass'], 0),
  # partida
  (r'unselect', [V+'deny'], 0), (r'hornet_select', [V+'spawn'], 0), (r'match_start|convo|portrait|pre_game', [V+'spawn', V+'respawn'], 0),
  (r'killed_in_lane|revenge|tower_got_denied', [V+'anger'], 0), (r'kill|streak|interrupt|parry', [V+'kill', V+'kill_arrow'], 0), (r'close_call|near_miss|unkillable|outnumbered|last_one', [V+'underattack', V+'anger'], 0),
  (r'big_|clutch|pick_up|see_money|rejuv', [V+'happy', V+'doubdam', V+'laugh'], 0), (r'hooked|grabbed|lassoed', [V+'anger'], 0), (r'use_', [V+'cast', V+'attack', V+'manta'], 0), (r'leave_base|leaving', [V+'respawn', V+'move'], 0), (r'hunt|enemy_', [V+'attack'], 0), (r'ally_', [V+'happy', V+'move'], 0), (r'^vo/', [V+'move', V+'lasthit'], 0)]
# sonidos que Vindicta no tiene: {nuevo: (origen, molde del que salen formato y volumen, ganancia extra)}. El volumen es el del sonido de dash propio de Bookworm
EXTRA = {f'player/movement/vindicta/sn_dash_jet_{i:02d}': (f'{M}dash_{i:02d}', f'player/movement/bookworm/bookworm_dash_sweetener_{i:02d}', 5) for i in (1, 2, 3)}
SHORT = r'effort|/ping/|pain_small'   # aca importa que sea corto
def pick(targets, sources, dur):
    """{destino: origen} repartiendo las lineas sin repetir mientras alcancen"""
    out = {}; used = {}
    for t in sorted(targets):
        for i, (pat, groups, g) in enumerate(MAP):
            if re.search(pat, t):
                c = [s for q in groups for s in sorted(sources) if re.match(re.escape(q)+r'(_?\d+(_\w+)?)?$', s)]
                if not c: raise SystemExit(f'sin origen: {pat} {groups}')
                if re.search(SHORT, t): c = sorted(c, key=lambda s: dur[s])[:max(6, len(c)*2//3)]
                k = used.get(i, 0); used[i] = k+1; out[t] = (c[k % len(c)], g); break
    return out
