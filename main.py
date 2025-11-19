import json
import math
import re

JSON_PATH = "data.json"
OUTPUT_PATH = "feature_data.json"


def compute_metrics(points):
    distances = []
    speeds = []
    pressures = []
    sizes = []

    for i in range(len(points)-1):
        x1, y1, t1 = points[i]["x"], points[i]["y"], points[i]["timestamp"]
        x2, y2, t2 = points[i+1]["x"], points[i+1]["y"], points[i+1]["timestamp"]
        distance = math.sqrt((x2-x1)**2 + (y2-y1)**2)
        dt = t2 - t1
        if dt > 0:
            velocity = distance/dt
            speeds.append(velocity)
        distances.append(distance)

        pressure, size = points[i]["pressure"], points[i+1]["size"]
        pressures.append(pressure)
        sizes.append(size)
    return {"distances": distances, "speeds": speeds, "pressures": pressures, "sizes": sizes}


def extract_features_per_stroke(stroke):
    points = stroke.get("data", [])

    if len(points) < 2:
        return {}

    metrics = compute_metrics(points)
    distances = metrics["distances"]
    speeds = metrics["speeds"]
    pressures = metrics["pressures"]
    sizes = metrics["sizes"]
    return {
        "num_points": len(points),
        "total_distance": sum(distances),
        "mean_distance": sum(distances)/len(distances) if distances else 0,
        "mean_speed": sum(speeds)/len(speeds) if speeds else 0,
        "max_speed": max(speeds) if speeds else 0,
        "mean_pressure": sum(pressures)/len(pressures) if pressures else 0,
        "mean_size": sum(sizes)/len(sizes) if sizes else 0,
    }


def feature_extraction_by_finger(repetition):
    finger_features = []

    for finger in repetition.get("fingers", []):
        finger_id = finger.get("finger_id", -1)
        strokes_features_list = []

        for stroke in finger.get("strokes", []):
            stroke_counter = stroke.get("strokeCounter", -1)
            features_per_stroke = extract_features_per_stroke(stroke)
            strokes_features_list.append({
                "strokeCounter": stroke_counter,
                "data": features_per_stroke
            })
        finger_features.append({
            "finger_id": finger_id,
            "strokes": strokes_features_list
        })
    return finger_features


if __name__ == '__main__':
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    all_features = {}

    for pid, pdata in data.items():

        all_features[pid] = {
            "demographics": pdata.get("demographics", {}),
            "gestures": []
        }

        for gesture in pdata.get("gestures", []):
            gesture_id = gesture.get("gesture_id", "unknown")

            gesture_features = {
                "gesture_id": gesture_id,
                "repetitions": []
            }

            for repetition in gesture.get("repetitions", []):
                repetition_id = repetition.get("repetitionID", "X")

                repetition_features = {
                    "repetition_id": repetition_id,
                    "fingers": feature_extraction_by_finger(repetition)
                }
                gesture_features["repetitions"].append(repetition_features)
            all_features[pid]["gestures"].append(gesture_features)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(all_features, f, ensure_ascii=False, indent=2)

    with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    content = re.sub(
        r'"demographics":\s*(\{.*?\})',
        lambda m: '"demographics": ' + json.dumps(
            json.loads(m.group(1)), separators=(",", ":")
        ),
        content,
        flags=re.S
    )

    content = re.sub(
        r'"data":\s*(\{.*?\})',
        lambda m: '"data": ' + json.dumps(
            json.loads(m.group(1)), separators=(",", ":")
        ),
        content,
        flags=re.S
    )

    # Datei überschreiben
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(content)
