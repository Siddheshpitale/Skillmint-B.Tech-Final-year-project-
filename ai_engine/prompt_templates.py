MCQ_GENERATION_PROMPT = """
You are an expert exam question creator. Generate {num_questions} multiple choice questions on the topic: "{topic}".
Difficulty level: {difficulty}

Rules:
- Each question must have exactly 4 options (A, B, C, D)
- Only ONE option must be correct
- Questions must be clear, unambiguous, and academically appropriate
- Return ONLY a valid JSON array, no markdown, no explanation outside the JSON

Required JSON format:
[
  {{
    "question": "Question text here?",
    "option_a": "First option",
    "option_b": "Second option",
    "option_c": "Third option",
    "option_d": "Fourth option",
    "correct_answer": "A",
    "explanation": "Brief explanation of why A is correct"
  }}
]
"""
