# Tiny Town Weather tiles

3D isometric town tiles for the Tiny Town Weather iPhone widget, rendered with Blender.
The widget loads `tiles/{place}-{day|night}-{weather}.png` for the city you're in.

- Places: `menlo` (Menlo Park, Palo Alto, Stanford, Atherton), `sf` (San Francisco), `generic` (everywhere else)
- Day weather: `clear`, `partly`, `cloudy`, `rain`, `snow`, `fog`
- Night weather: `clear`, `cloudy`, `rain`, `snow`

Render one tile: `python render/town.py -- menlo day-rain out.png` (needs `pip install bpy pillow`).
