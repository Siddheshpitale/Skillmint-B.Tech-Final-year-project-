from ai_engine.services import QuestionGeneratorService
from .models import Question, Exam


class ExamService:
    """Service to manage exam operations"""
    
    @staticmethod
    def generate_questions_for_exam(exam, count=10, question_type='mcq'):
        """
        Generate questions for an exam using AI
        
        Args:
            exam (Exam): Exam instance
            count (int): Number of questions to generate
            question_type (str): Type of questions (mcq, true_false, short_answer)
        
        Returns:
            tuple: (success: bool, message: str, questions_created: int)
        """
        
        try:
            # Generate questions using AI
            questions_data = QuestionGeneratorService.generate_questions(
                topic=exam.topic,
                difficulty=exam.difficulty,
                count=count,
                question_type=question_type
            )
            
            if not questions_data:
                return (False, "Failed to generate questions. Please check your API key.", 0)
            
            # Get current max order for this exam
            max_order = Question.objects.filter(exam=exam).count()
            
            # Create Question objects
            questions_created = 0
            for idx, q_data in enumerate(questions_data, 1):
                Question.objects.create(
                    exam=exam,
                    question_text=q_data['question'],
                    question_type=question_type,
                    options=q_data.get('options'),
                    correct_answer=q_data['correct_answer'],
                    marks=q_data.get('marks', 2 if question_type == 'mcq' else 1),
                    difficulty=q_data.get('difficulty', exam.difficulty),
                    explanation=q_data.get('explanation', ''),
                    order=max_order + idx
                )
                questions_created += 1
            
            return (True, f"Successfully generated {questions_created} questions!", questions_created)
            
        except Exception as e:
            return (False, f"Error: {str(e)}", 0)