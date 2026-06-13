from google import genai
import json
from django.conf import settings


class QuestionGeneratorService:

    @staticmethod
    def generate_questions(topic, difficulty='medium', count=10, question_type='mcq'):
        topics = [t.strip() for t in topic.split(',') if t.strip()]

        if not topics:
            return []

        base_count = count // len(topics)
        remainder = count % len(topics)
        all_questions = []

        for i, single_topic in enumerate(topics):
            per_topic_count = base_count + (1 if i < remainder else 0)
            if per_topic_count == 0:
                continue

            questions = QuestionGeneratorService._generate_for_single_topic(
                single_topic, difficulty, per_topic_count, question_type
            )
            for q in questions:
                q['source_topic'] = single_topic
            all_questions.extend(questions)

        return all_questions

    @staticmethod
    def _generate_for_single_topic(topic, difficulty, count, question_type):
        prompt = QuestionGeneratorService._build_prompt(topic, difficulty, count, question_type)

        try:
            client = genai.Client(api_key=settings.GEMINI_API_KEY)

            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    max_output_tokens=8192,
                    temperature=0.7,
                    thinking_config=genai.types.ThinkingConfig(
                       thinking_budget=0
                    )
                )
            )

            content = response.text.strip()
            print(f"DEBUG [{topic}]: Raw response start: {content[:300]}")

            content = QuestionGeneratorService._clean_json_response(content)
            questions = json.loads(content)

            if not isinstance(questions, list):
                print(f"ERROR [{topic}]: Response is not a list")
                return []

            print(f"DEBUG [{topic}]: Generated {len(questions)} questions successfully")
            return questions[:count]

        except json.JSONDecodeError as e:
            print(f"JSON ERROR [{topic}]: {e}")
            print(f"Cleaned content was: {content[:300]}")
            return []
        except Exception as e:
            print(f"GEMINI ERROR [{topic}]: {e}")
            import traceback
            traceback.print_exc()
            return []

    @staticmethod
    def _build_prompt(topic, difficulty, count, question_type):

        difficulty_guide = {
            'easy': 'Basic definitions, direct recall, foundational concepts',
            'medium': 'Application of concepts, moderate reasoning, problem solving',
            'hard': 'Deep analysis, edge cases, tricky distinctions, multi-step reasoning'
        }.get(difficulty.lower(), 'Moderate reasoning and application')

        if question_type == 'mcq':
            return f"""You are an expert academic exam question creator across all engineering and science disciplines.

Generate exactly {count} multiple choice questions on the topic: "{topic}"
Difficulty: {difficulty.upper()} — {difficulty_guide}

Rules:
- Questions must be strictly about "{topic}"
- All 4 options must be plausible, not obviously wrong
- For Hard difficulty: test deep understanding, not just memorization
- No repeated or similar questions
- Return ONLY a valid JSON array, no markdown, no explanation

JSON format:
[
  {{
    "question": "Question text?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": "Option A",
    "explanation": "Why this is correct",
    "difficulty": "{difficulty}",
    "marks": 2
  }}
]

Generate exactly {count} questions. Return ONLY the JSON array."""

        elif question_type == 'true_false':
            return f"""You are an expert academic exam question creator across all engineering and science disciplines.

Generate exactly {count} True/False questions on the topic: "{topic}"
Difficulty: {difficulty.upper()} — {difficulty_guide}

Rules:
- Questions must be strictly about "{topic}"
- Return ONLY a valid JSON array, no markdown

JSON format:
[
  {{
    "question": "Statement to evaluate",
    "options": ["True", "False"],
    "correct_answer": "True",
    "explanation": "Why this is true/false",
    "difficulty": "{difficulty}",
    "marks": 1
  }}
]

Generate exactly {count} questions. Return ONLY the JSON array."""

        else:
            return f"""You are an expert academic exam question creator across all engineering and science disciplines.

Generate exactly {count} short answer questions on the topic: "{topic}"
Difficulty: {difficulty.upper()} — {difficulty_guide}

Rules:
- Questions must be strictly about "{topic}"
- Return ONLY a valid JSON array, no markdown

JSON format:
[
  {{
    "question": "Question text?",
    "options": null,
    "correct_answer": "Expected answer",
    "explanation": "Explanation",
    "difficulty": "{difficulty}",
    "marks": 3
  }}
]

Generate exactly {count} questions. Return ONLY the JSON array."""

    @staticmethod
    def _clean_json_response(content):
        content = content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            parts = content.split("```")
            if len(parts) >= 3:
                content = parts[1]
            # if Gemini only wraps opening fence, take everything after
            elif len(parts) == 2:
                content = parts[1]
        return content.strip()