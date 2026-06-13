def clean_ai_response(raw_text):
    """
    Strips ```json and ``` markdown fences, leading/trailing whitespace.
    Returns clean JSON string ready for json.loads()
    """
    content = raw_text.strip()

    # Remove markdown code blocks (```json or ```)
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0]
    elif "```" in content:
        # If multiple ``` are present, take content between the first two
        if content.count("```") >= 2:
            content = content.split("```")[1].split("```")[0]
        else:
            content = content.replace("```", "")
    
    return content.strip()
