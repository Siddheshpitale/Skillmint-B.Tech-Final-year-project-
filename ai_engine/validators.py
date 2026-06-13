def validate_ai_questions(questions_list):
    """
    Validates AI-generated question JSON before saving.
    Returns (is_valid: bool, errors: list)
    """
    errors = []
    required_keys = ['question', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_answer', 'explanation']
    valid_answers = ['A', 'B', 'C', 'D']

    if not isinstance(questions_list, list):
        return False, ["Response is not a JSON list."]

    for i, q in enumerate(questions_list):
        q_num = i + 1
        # Check required keys
        missing_keys = [key for key in required_keys if key not in q]
        if missing_keys:
            errors.append(f"Q{q_num}: Missing keys {missing_keys}")
            continue

        # Check for empty fields
        for key in required_keys:
            if not str(q[key]).strip():
                errors.append(f"Q{q_num}: Field '{key}' is empty.")

        # Check correct_answer format
        if str(q['correct_answer']).upper() not in valid_answers:
            errors.append(f"Q{q_num}: Invalid correct_answer '{q['correct_answer']}'. Must be A, B, C, or D.")

    is_valid = len(errors) == 0
    return is_valid, errors
