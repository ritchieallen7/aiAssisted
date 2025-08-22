class Assessment:
    def __init__(self, assessment_id, discipline, user_assessment, user_items, items):
        self.assessment_id = assessment_id
        self.discipline = discipline
        self.user_assessment = user_assessment
        self.user_items = user_items
        self.items = items
        self.combined_items = []

    def __str__(self):
        return f"Assessment(id={self.assessment_id}, discipline={self.discipline})"

    def combine_and_format_items(self):
        try:
            items_keyed_by_item_id = {item["itemID"]: item for item in self.items}
            for user_item in self.user_items:
                item = items_keyed_by_item_id[user_item.id]
                combined_item = {
                    "meta": {
                        "item_id": user_item.id,
                        "challenge_id": item["questions"][0]["challengeID"],
                    },
                    "system_provided": {
                        k: v
                        for k, v in item["questions"][0].items()
                        if k not in {"challengeID"}
                    },
                    "user_provided": {
                        k: v
                        for k, v in vars(user_item).items() # vars() provides access to all attributes and their values as a dictionary, only required for models
                        if k not in {"id", "marked", "correct"}
                    },
                }
                self.combined_items.append(combined_item)
        except Exception as e:
            print(e)
            self.combined_items = []

    def remove_empty_keys_and_indexes(self): # empty keys would add unnecessary prompt tokens to the llm call
        def remove_all_empty(data):
            if isinstance(data, dict):
                return {
                    k: remove_all_empty(v) for k, v in data.items() if v or v is False
                }
            elif isinstance(data, list):
                return [
                    remove_all_empty(item) for item in data if item or item is False
                ]
            else:
                return data

        self.combined_items = remove_all_empty(self.combined_items)
