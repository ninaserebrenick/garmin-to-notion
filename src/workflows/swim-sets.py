from dotenv import load_dotenv

from src.helpers import get_garmin_client, get_notion_client

# Tabela "Natação por série" no Notion
DATABASE_ID = "43e5f7884ac681d698bbe500bf552fc0"


def pace_per_100m(seconds, meters):
    total = round(seconds / meters * 100)
    return f"{total // 60}:{total % 60:02d}"


def series_exists(notion, activity_id, number):
    result = notion.databases.query(
        database_id=DATABASE_ID,
        filter={"and": [
            {"property": "ID Garmin", "number": {"equals": activity_id}},
            {"property": "Série", "number": {"equals": number}},
        ]},
    )
    return bool(result["results"])


def main():
    load_dotenv()
    garmin, _ = get_garmin_client()
    notion, _ = get_notion_client()

    for activity in garmin.get_activities(0, 30):
        type_key = activity.get("activityType", {}).get("typeKey", "")
        if "swimming" not in type_key:
            continue

        activity_id = activity["activityId"]
        date = activity["startTimeGMT"].replace(" ", "T") + "+00:00"
        laps = garmin.get_activity_splits(activity_id).get("lapDTOs", [])
        # Descansos têm distância zero e ficam de fora
        series = [lap for lap in laps if lap.get("distance")]

        for number, lap in enumerate(series, start=1):
            if series_exists(notion, activity_id, number):
                continue

            meters = round(lap["distance"])
            seconds = lap["duration"]
            notion.pages.create(
                parent={"database_id": DATABASE_ID},
                properties={
                    "Nome": {"title": [{"text": {"content": f"{date[:10]} · {meters} m"}}]},
                    "Data": {"date": {"start": date}},
                    "Série": {"number": number},
                    "Distância (m)": {"number": meters},
                    "Tempo (s)": {"number": round(seconds, 1)},
                    "Ritmo /100m": {"rich_text": [{"text": {"content": pace_per_100m(seconds, meters)}}]},
                    "FC média": {"number": lap.get("averageHR")},
                    "FC máx": {"number": lap.get("maxHR")},
                    "ID Garmin": {"number": activity_id},
                },
            )


if __name__ == "__main__":
    main()
