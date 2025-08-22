class UserItem:
    def __init__(self, id, answer_given, user_audio_url, marked, correct):
        self.id = id
        self.answer_given = answer_given
        self.user_audio_url = user_audio_url
        self.marked = marked
        self.correct = correct

    def __str__(self):
        return (
            f"UserItem(id={self.id}, answer_given={self.answer_given}, "
            f"user_audio_url={self.user_audio_url}, marked={self.marked}, correct={self.correct})"
        )
