# Run with: NatronRenderer -t probe_plugins.py  (prints the OpenFX plugin IDs this Natron build has, one per line)
import NatronEngine
ids = NatronEngine.natron.getPluginIDs()
print('PLUGINS', len(ids))
for i in sorted(ids):
    print('PLUGIN', i)
