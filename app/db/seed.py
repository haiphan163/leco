"""Seed the database with sample problems."""

from app.db.base import SessionLocal
from app.db.repositories.problems import ProblemRepository
from app.db.errors import EntityDoesNotExist
from app.models.domain.problems import DifficultyLevel


TWO_SUM = {
    "title": "Two Sum",
    "description": (
        "Given an array of integers `nums` and an integer `target`, "
        "return indices of the two numbers such that they add up to `target`.\n\n"
        "You may assume that each input would have **exactly one solution**, "
        "and you may not use the same element twice.\n\n"
        "You can return the answer in any order."
    ),
    "difficulty": DifficultyLevel.EASY,
    "tags": ["array", "hash-table"],
    "examples": [
        {
            "input": "nums = [2,7,11,15], target = 9",
            "output": "[0,1]",
            "explanation": "Because nums[0] + nums[1] == 9, we return [0, 1].",
        },
        {
            "input": "nums = [3,2,4], target = 6",
            "output": "[1,2]",
            "explanation": None,
        },
        {
            "input": "nums = [3,3], target = 6",
            "output": "[0,1]",
            "explanation": None,
        },
    ],
    "constraints": (
        "2 <= nums.length <= 10^4\n"
        "-10^9 <= nums[i] <= 10^9\n"
        "-10^9 <= target <= 10^9\n"
        "Only one valid answer exists."
    ),
    "test_cases": [
        {"input": "4\n2 7 11 15\n9", "expected_output": "0 1"},
        {"input": "3\n3 2 4\n6", "expected_output": "1 2"},
        {"input": "2\n3 3\n6", "expected_output": "0 1"},
        {"input": "5\n1 5 3 7 2\n9", "expected_output": "1 3"},
        {"input": "4\n-1 -2 -3 -4\n-6", "expected_output": "1 3"},
        {"input": "3\n0 4 -4\n0", "expected_output": "0 2"},
        {"input": "6\n1 2 3 4 5 6\n11", "expected_output": "4 5"},
        {"input": "4\n1000000000 -1000000000 3 4\n7", "expected_output": "2 3"},
    ],
}


def seed():
    session = SessionLocal()
    try:
        repo = ProblemRepository(session=session)
        try:
            repo.get_problem_by_slug("two-sum")
            print("'Two Sum' already exists, skipping.")
        except EntityDoesNotExist:
            repo.create_problem(**TWO_SUM)
            print("Seeded 'Two Sum' problem.")
    finally:
        session.close()


if __name__ == "__main__":
    seed()
