# Ontwerp plattegrond verspaning

Voorbeeldtekeningen die met de gebruiker zijn afgesproken (zie het kopje PLANNED in
`Skills/floor-plan-machining.md`). Dit is alleen een ontwerp; de app zelf tekent met
`utils/stelling_tekening.py`.

| Bestand | Wat |
|---|---|
| `plattegrond_voorbeeld.png` / `.svg` | De afgesproken plattegrond (voorbeeld 7); de svg heeft bewegende robots |
| `plattegrond_voorbeeld_8.png` | Voorbeeld 8 (afgesproken): heftruckpad, parkeerplaats gereed product bij de Emag, wasgedeelte bij Vertanden. Gemaakt uit de app (`utils/plattegrond_tekening.py`) |
| `plattegrond_voorbeeld_9.png` | Voorbeeld 9 (ter goedkeuring): CTX400 en HEC500D 1 (FR005) links onder met de Broots (BR001) erboven. Gemaakt uit de app |
| `plattegrond_voorbeeld_10.png` | Voorbeeld 10 (ter goedkeuring): Centraal magazijn links boven, tegenover het heftruckpad: Kardex paternosterkast (recht tegenover de Broots), smal looppad, parkeerplaats UB Harderij en Verzinken (4 breed, 2 hoog, voor De Gier-bakken zoals Gereed product). Alleen getekend, nog zonder functies |
| `plattegrond_voorbeeld.py` | Maakt de svg (bak/pallet uit de logistiek-app, machines uit `components/machine_tekening.py`) |
| `robot_animatie.py` / `.svg` | Bewegende KUKA-robot: pakt links, legt rechts neer |
| `bundels_voorbeeld.py` / `.png` | Drie stijlen bundels; gekozen: A (rond) |

Opnieuw maken (vanuit de hoofdmap):

```
python tools/ontwerp_plattegrond/plattegrond_voorbeeld.py
python tools/ontwerp_plattegrond/robot_animatie.py
```
