import json


def compact(rows, limit=320):
    result = []
    for row in rows:
        item = [row['path'],row['id'][:16],row['visibility']]
        if len(json.dumps(result+[item],ensure_ascii=True).encode()) > limit:
            break
        result.append(item)
    return result
