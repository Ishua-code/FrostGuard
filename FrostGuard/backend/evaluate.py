"""Run an explicitly synthetic labelled dataset; positive = score >=25."""
import json
from pathlib import Path
from engine import analyze
DATA=Path(__file__).parent/"data"/"demo_dataset.json"
def evaluate():
    rows=json.loads(DATA.read_text())
    cm={"true_positive":0,"true_negative":0,"false_positive":0,"false_negative":0}
    results=[]
    for row in rows:
        r=analyze(row["content"],row["type"])
        predicted="suspicious" if r["score"]>=25 else "benign"
        outcome=("true_" if predicted==row["label"] else "false_")+("positive" if predicted=="suspicious" else "negative")
        cm[outcome]+=1
        results.append({"id":row["id"],"label":row["label"],"predicted":predicted,"score":r["score"],"categories":r["categories"]})
    total=len(rows)
    return {"dataset":"synthetic illustrative examples, not a real-world benchmark","threshold":25,"count":total,"confusion_matrix":cm,"accuracy":round((cm["true_positive"]+cm["true_negative"])/total,4),"results":results}
if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))
