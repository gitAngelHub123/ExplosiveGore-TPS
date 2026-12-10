# Explosiones con gore (Explosive Gore) - Borderlands: The Pre-Sequel
# Los enemigos que mueren por una explosión revientan en pedazos y sueltan mucha más sangre,
# al estilo de la escopeta Flayer de The Pre-Sequel.
# MIT License (c) 2026 Angel - ver LICENSE
import random
from pathlib import Path

import unrealsdk
from mods_base import build_mod, BoolOption, SliderOption, SpinnerOption, hook
from unrealsdk.hooks import Type

REGISTRO = Path(__file__).parent / "registro.txt"
EXPLOSIVOS = ("rocket", "grenade", "explosive", "explosion")
PARTICULAS = [
    "FX_GOR_Particles.Particles.Blood.Part_Gib_Explosion",
    "FX_GOR_Particles.Particles.Blood.Part_Gore_RibbonSquirt",
    "FX_GOR_Particles.Particles.Part_GenericBloodhit",
]

op_reventar = BoolOption("Reventar en pedazos", True,
                         description="Los enemigos muertos por explosión revientan en pedazos.")
op_sangre = SliderOption("Cantidad de sangre", 5, 1, 10, 1, is_integer=True,
                         description="Nivel de sangre extra en cada muerte explosiva, de 1 a 10.")
op_todas = BoolOption("También con balas", False,
                      description="Aplicar el gore a todas las muertes, no solo a las explosivas.")



def log(t):
    try:
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(str(t) + "\n")
    except Exception:
        pass


def _cargar():
    """Busca las partículas en cada muerte. No se guardan: al cambiar de mapa el juego
    las libera y un puntero viejo hace caer el juego (crash en pyunrealsdk)."""
    plantillas = []
    for p in PARTICULAS:
        try:
            plantillas.append(unrealsdk.find_object("ParticleSystem", p))
        except Exception:
            pass
    return plantillas


def _es_explosivo(tipo):
    try:
        n = tipo.Name.lower() if hasattr(tipo, "Name") else str(tipo).lower()
    except Exception:
        n = str(tipo).lower()
    return any(e in n for e in EXPLOSIVOS)


def _sangre(pawn):
    cant = int(op_sangre.value) * 5   # nivel 1-10 del menú = 5-50 chorros reales
    try:
        pool = pawn.WorldInfo.MyEmitterPool
        loc = pawn.Location
    except Exception as e:
        log("sin pool: " + str(e))
        return
    plantillas = _cargar()
    if not plantillas:
        return
    for i in range(cant):
        t = plantillas[i % len(plantillas)]
        try:
            rot = unrealsdk.make_struct("Rotator", Pitch=random.randint(-16000, 16000), Yaw=random.randint(0, 65535), Roll=0)
            pos = unrealsdk.make_struct("Vector", X=loc.X + random.uniform(-70, 70), Y=loc.Y + random.uniform(-70, 70), Z=loc.Z + random.uniform(0, 90))
            pool.SpawnEmitter(t, pos, rot)
        except Exception as e:
            log("error sangre: " + str(e))
            return


def _reventar(pawn, killer, tipo):
    try:
        loc = pawn.Location
        mom = unrealsdk.make_struct("Vector", X=0.0, Y=0.0, Z=300.0)
        return bool(pawn.TryFullBodyGib(999999.0, killer, tipo, None, loc, mom))
    except Exception as e:
        log("TryFullBodyGib falló: " + str(e))
    return False


@hook("WillowGame.WillowAIPawn:Died", Type.POST)
def _muerte(obj, args, ret, fn):
    try:
        tipo = args.DamageType
        if not (op_todas.value or _es_explosivo(tipo)):
            return
        _sangre(obj)
        if op_reventar.value:
            _reventar(obj, args.Killer, tipo)
    except Exception as e:
        log("error muerte: " + str(e))


try:
    if REGISTRO.exists() and REGISTRO.stat().st_size > 1_000_000:
        REGISTRO.write_text("", encoding="utf-8")
except Exception:
    pass
log("=== Explosiones con gore 1.0.0 cargado")
def _textos(ingles):
    if ingles:
        op_reventar.display_name = "Blow apart"
        op_reventar.description = "Enemies killed by explosions burst into pieces."
        op_sangre.display_name = "Blood amount"
        op_sangre.description = "Extra blood on every explosive kill, from 1 to 10."
        op_todas.display_name = "Bullets too"
        op_todas.description = "Apply the gore to every kill, not only explosive ones."
    else:
        op_reventar.display_name = "Reventar en pedazos"
        op_reventar.description = "Los enemigos muertos por explosión revientan en pedazos."
        op_sangre.display_name = "Cantidad de sangre"
        op_sangre.description = "Nivel de sangre extra en cada muerte explosiva, de 1 a 10."
        op_todas.display_name = "También con balas"
        op_todas.description = "Aplicar el gore a todas las muertes, no solo a las explosivas."
    for o in (op_reventar, op_sangre, op_todas):
        o.description_title = o.display_name


def _aplicar_idioma(_op, valor):
    _textos(valor == "English")


op_idioma = SpinnerOption("Idioma / Language", "Español", ["Español", "English"], wrap_enabled=True,
                          description="Idioma del menú del mod / Mod menu language. "
                                      "Cierra y vuelve a abrir el menú / Close and reopen the menu.",
                          on_change_anytime=_aplicar_idioma)

build_mod(options=[op_idioma, op_reventar, op_sangre, op_todas])
_aplicar_idioma(op_idioma, op_idioma.value)
