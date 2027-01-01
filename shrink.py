import pickle

with open("similarity.pkl", "rb") as f:
    sim = pickle.load(f)

neighbors = []
for i, row in enumerate(sim):
    ranked = sorted(enumerate(row), key=lambda x: x[1], reverse=True)
    neighbors.append([j for j, _ in ranked if j != i][:5])

with open("neighbors.pkl", "wb") as f:
    pickle.dump(neighbors, f)

print("neighbors.pkl ban gayi:", len(neighbors))