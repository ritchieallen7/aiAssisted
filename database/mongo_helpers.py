from .db_client import get_db_client

db = get_db_client()


def get_user_assessment_by_id(assessment_id, projection_fields=None):
    try:
        projection_fields = projection_fields or {}
        return db.user_assessments.find_one(
            {"uniqueAssessmentID": assessment_id}, projection_fields
        )
    except Exception as e:
        print(e)
        return {}


def get_user_items_by_assessment_id_and_discipline(
    assessment_id, discipline, projection_fields=None
):
    try:
        projection_fields = projection_fields or {}
        return list(
            db.user_assessment_items.find(
                {"uniqueAssessmentID": assessment_id, "discipline": discipline.upper()},
                projection_fields,
            )
        )
    except Exception as e:
        print(e)
        return []


def get_items_by_ids(id_list, projection_fields=None):
    try:
        return list(
            db.assessment_items.find({"itemID": {"$in": id_list}}, projection_fields)
        )
    except Exception as e:
        print(e)
        return []
