"""Build the offline student page with Python 3.9+."""
import json
from pathlib import Path
import unicodedata


SRC = Path(__file__).resolve().parent           # contests/knowledge-engineering/src/：课程数据与模板
ROOT = SRC.parent / "content"           # 成品 index.html 所在目录
TOKEN = "__COURSE_DATA__"


def build():
    course = json.loads((SRC / "lesson-course.json").read_text(encoding="utf-8"))
    bank = json.loads((SRC / "practice-bank.json").read_text(encoding="utf-8"))
    course["practiceBank"] = bank
    modules = course["modules"]
    questions = course["exam"]["questions"]
    written = course["exam"]["written"]
    for day, expected in ((1, 90), (2, 90), (3, 40)):
        minutes = sum(module["minutes"] for module in modules if module["day"] == day)
        if minutes != expected:
            raise ValueError(f"Day {day} has {minutes} minutes, expected {expected}.")
    if any(module["day"] not in (0, 1, 2, 3) for module in modules):
        raise ValueError("Each module must belong to day 0, 1, 2 or 3.")
    if len(questions) != 10 or [question["points"] for question in written] != [20, 20, 20]:
        raise ValueError("The mock must have ten single-choice and three 20-point written questions.")
    components = [component for module in modules for component in module["components"]]
    practice = [question for group in bank for question in group["questions"]]
    practice_quizzes = [question for question in practice if question["type"] == "mcq-quiz"]
    practice_written = [question for question in practice if question["type"] == "written"]
    for group in bank:
        types = [item["type"] for item in group["questions"]]
        if types != ["mcq-quiz"] * 6 + ["written"] * 4:
            raise ValueError(f'{group["id"]} needs six single-choice and four written questions.')
    if any(group["day"] not in (1, 2) for group in bank):
        raise ValueError("Each practice group must belong to day 1 or day 2.")
    for day in (1, 2):
        total = sum(len(group["questions"]) for group in bank if group["day"] == day)
        if total < 50:
            raise ValueError(f"Day {day} has {total} practice questions, expected at least 50.")
    quizzes = questions + [item for item in components if item["type"] == "mcq-quiz"] + practice_quizzes
    if any(sum(option["correct"] for option in quiz["options"]) != 1 for quiz in quizzes):
        raise ValueError("Each single-choice question must have exactly one correct option.")
    fields = [field for item in components if item["type"] == "worksheet" for field in item["fields"]]
    if len(bank) != len({group["id"] for group in bank}):
        raise ValueError("Duplicate practice group ID.")
    ids = [item["id"] for item in modules + quizzes + fields + written + practice_written]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate task or question ID.")
    for component in components:
        if component["type"] == "ref-quiz" and component["ref"] not in ids:
            raise ValueError(f'Referenced question "{component["ref"]}" does not exist.')

    prompts = [item["question"] for item in quizzes] + [
        item["prompt"] for item in fields + written + practice_written
    ]
    normalized_prompts = {
        "".join(char for char in unicodedata.normalize("NFKC", prompt).casefold() if char.isalnum())
        for prompt in prompts
    }
    if len(prompts) != len(normalized_prompts):
        raise ValueError("Duplicate question prompt in the course, mock, or practice bank.")

    template = (SRC / "course-template.html").read_text(encoding="utf-8")
    if template.count(TOKEN) != 1:
        raise ValueError("The template needs exactly one course data placeholder.")
    data = json.dumps(course, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (ROOT / "index.html").write_text(template.replace(TOKEN, data), encoding="utf-8")
    print("index.html: 2 x 90 minutes + 40-minute sprint, 10 single-choice and 3 written questions.")
    print(f"Practice bank: {len(bank)} groups, {len(practice_quizzes)} single-choice and {len(practice_written)} written.")
    for day in (1, 2):
        print(f"  Day {day}: {sum(len(group['questions']) for group in bank if group['day'] == day)} questions.")


if __name__ == "__main__":
    build()
