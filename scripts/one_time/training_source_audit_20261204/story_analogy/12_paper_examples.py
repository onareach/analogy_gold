"""Do the paper's Table 1/9 examples and Table 8 seed demonstrations occur in StoryAnalogy.csv?"""
from common import load_pairs, norm

rows = load_pairs()
probes = {
    "Table1 PP": "The stream becomes a river. The river continues to flow along the same path for a long time.",
    "Table1 ROC": "They left him the key to the entrance. When Tom went over he realized it was the wrong key.",
    "Table1 WA(a)": "Foundations are poured to support the walls and roofs of buildings.",
    "Table1 WA(b)": "His memory has broken into fragmented pieces.",
    "Table1 CN": "The student opens the book and begins to read.",
    "Table9 PP": "Fertilize the soil. Mix seeds into the fertilized soil.",
    "Table9 CN": "The trigger is pulled and the pistol shoots. The gun fires.",
    "Fig1 virus": "The virus invades cells.",
    "Table8 seed": "Magma rises from deep in the earth. The magma goes into volcanos.",
    "Table8 seed2": "Security guards monitor the doors of the factory.",
    "Table8 seed3": "Morgan enjoyed long walks on the beach.",
    "Table8 seed4": "Lenny liked to climb trees.",
    "Table3 MCQ source": "Carbonic acid in rainwater breaks down rock. Plants grow in rock.",
}
for k, p in probes.items():
    hits = [r for r in rows if norm(p) in norm(r["s1"]) or norm(p) in norm(r["s2"])]
    print(f"{k}: {len(hits)} row(s)")
    for r in hits[:3]:
        print("   row", r["row"], r["domain"], "E=", r["entity"], "R=", r["relation"], "|", r["s1"], "||", r["s2"])
