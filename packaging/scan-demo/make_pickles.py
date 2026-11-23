import builtins
import pickle
from pathlib import Path

class SuspiciousDemo:
    def __reduce__(self):
        return (builtins.eval, ("1 + 1",))

output = Path("packaging/scan-demo/suspicious.pkl")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open("wb") as f:
    pickle.dump(SuspiciousDemo(), f)

print(f"Pickle de démonstration créé : {output}")
print("Attention : ne pas désérialiser ce fichier.")
