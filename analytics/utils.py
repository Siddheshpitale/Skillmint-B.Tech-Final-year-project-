def calculate_percentage(score, total):
    """
    Calculates percentage rounded to 2 decimal places.
    Handles division by zero.
    """
    if not total or total <= 0:
        return 0.0
    
    percentage = (score / total) * 100
    return round(float(percentage), 2)
