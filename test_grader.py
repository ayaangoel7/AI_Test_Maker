
import re
from difflib import SequenceMatcher

class TestGrader:
    def __init__(self, ai_engine):
        self.ai_engine = ai_engine

    def grade_test(self, test_data, user_answers):
        results = {
            'questions': [],
            'total_score': 0,
            'total_marks': test_data['total_marks']
        }

        for i, question in enumerate(test_data['questions'], 1):
            user_answer = user_answers.get(i, "")

            # Grade based on question type
            if question['type'] == 'MCQ':
                result = self.grade_mcq(question, user_answer)
            elif question['type'] == 'Very Short':
                result = self.grade_very_short(question, user_answer)
            elif question['type'] in ['Short(I)', 'Short(II)']:
                result = self.grade_short_answer(question, user_answer)
            else:  # Long Answer
                result = self.grade_long_answer(question, user_answer)

            results['questions'].append(result)
            results['total_score'] += result['marks_earned']

        return results

    def grade_mcq(self, question, user_answer):
        correct = question['correct_answer'].strip()
        user = user_answer.strip()

        # Extract option letter for comparison
        correct_letter = correct[0].upper() if correct else ''
        user_letter = user[0].upper() if user else ''

        is_correct = (correct_letter == user_letter) or (correct.lower() == user.lower())

        return {
            'question': question['question'],
            'type': question['type'],
            'user_answer': user_answer if user_answer else "No answer",
            'correct_answer': correct,
            'marks_possible': question['marks'],
            'marks_earned': question['marks'] if is_correct else 0,
            'feedback': 'Correct!' if is_correct else f'Incorrect. The correct answer is {correct}'
        }

    def grade_very_short(self, question, user_answer):
        if not user_answer or not user_answer.strip():
            return {
                'question': question['question'],
                'type': question['type'],
                'user_answer': 'No answer',
                'correct_answer': question['correct_answer'],
                'marks_possible': question['marks'],
                'marks_earned': 0,
                'feedback': 'No answer provided'
            }

        correct = question['correct_answer'].lower().strip()
        user = user_answer.lower().strip()

        # Check exact match
        if correct == user:
            marks = question['marks']
            feedback = 'Correct!'
        # Check keywords
        elif any(word in user for word in correct.split()):
            marks = question['marks']
            feedback = 'Correct! (Keywords matched)'
        # Check similarity
        else:
            similarity = SequenceMatcher(None, correct, user).ratio()
            if similarity > 0.7:
                marks = question['marks']
                feedback = 'Correct! (Close match)'
            else:
                marks = 0
                feedback = f'Incorrect. Expected: {question["correct_answer"]}'

        return {
            'question': question['question'],
            'type': question['type'],
            'user_answer': user_answer,
            'correct_answer': question['correct_answer'],
            'marks_possible': question['marks'],
            'marks_earned': marks,
            'feedback': feedback
        }

    def grade_short_answer(self, question, user_answer):
        if not user_answer or not user_answer.strip():
            return {
                'question': question['question'],
                'type': question['type'],
                'user_answer': 'No answer',
                'correct_answer': question['correct_answer'],
                'marks_possible': question['marks'],
                'marks_earned': 0,
                'feedback': 'No answer provided'
            }

        # Use embedding similarity for short answers
        try:
            user_emb = self.ai_engine.get_embeddings(user_answer)
            correct_emb = self.ai_engine.get_embeddings(question['correct_answer'])

            similarity = self.ai_engine.compute_similarity(user_emb, correct_emb)

            # Score based on similarity
            max_marks = question['marks']

            if similarity > 0.85:
                marks = max_marks
                feedback = 'Excellent answer!'
            elif similarity > 0.70:
                marks = max_marks * 0.9
                feedback = 'Very good answer with minor gaps'
            elif similarity > 0.55:
                marks = max_marks * 0.7
                feedback = 'Good answer but missing some key points'
            elif similarity > 0.40:
                marks = max_marks * 0.5
                feedback = 'Partial answer, several key points missing'
            elif similarity > 0.25:
                marks = max_marks * 0.3
                feedback = 'Answer somewhat relevant but incomplete'
            else:
                marks = 0
                feedback = 'Answer does not address the question adequately'

            marks = round(marks, 1)

        except Exception as e:
            # Fallback to keyword matching
            correct_words = set(question['correct_answer'].lower().split())
            user_words = set(user_answer.lower().split())
            overlap = len(correct_words & user_words) / len(correct_words) if correct_words else 0

            marks = round(question['marks'] * overlap, 1)
            feedback = f'Keyword match: {int(overlap*100)}%'

        return {
            'question': question['question'],
            'type': question['type'],
            'user_answer': user_answer,
            'correct_answer': question['correct_answer'],
            'marks_possible': question['marks'],
            'marks_earned': marks,
            'feedback': feedback
        }

    def grade_long_answer(self, question, user_answer):
        if not user_answer or not user_answer.strip():
            return {
                'question': question['question'],
                'type': question['type'],
                'user_answer': 'No answer',
                'correct_answer': question['correct_answer'],
                'marks_possible': question['marks'],
                'marks_earned': 0,
                'feedback': 'No answer provided'
            }

        # Use AI for semantic evaluation
        try:
            prompt = f"""Grade the following answer to a question. Provide a score out of {question['marks']} and brief feedback.

Question: {question['question']}

Model Answer: {question['correct_answer']}

Student Answer: {user_answer}

Evaluate the student answer based on:
1. Accuracy of information
2. Completeness of coverage
3. Understanding of concepts
4. Logical structure

Provide your response in this format:
Score: X/{question['marks']}
Feedback: [Brief feedback explaining the score]
"""

            response = self.ai_engine.generate_text(prompt, max_tokens=300, temperature=0.3)

            # Extract score
            score_match = re.search(r'Score:\s*(\d+\.?\d*)', response)
            if score_match:
                marks = float(score_match.group(1))
                marks = min(marks, question['marks'])
            else:
                # Fallback to embedding similarity
                user_emb = self.ai_engine.get_embeddings(user_answer)
                correct_emb = self.ai_engine.get_embeddings(question['correct_answer'])
                similarity = self.ai_engine.compute_similarity(user_emb, correct_emb)
                marks = round(question['marks'] * max(0, min(1, similarity)), 1)

            # Extract feedback
            feedback_match = re.search(r'Feedback:\s*(.+)', response, re.DOTALL)
            if feedback_match:
                feedback = feedback_match.group(1).strip()
            else:
                feedback = 'Answer evaluated'

        except Exception as e:
            # Fallback to embedding similarity
            try:
                user_emb = self.ai_engine.get_embeddings(user_answer)
                correct_emb = self.ai_engine.get_embeddings(question['correct_answer'])
                similarity = self.ai_engine.compute_similarity(user_emb, correct_emb)

                marks = round(question['marks'] * similarity, 1)
                feedback = f'Evaluated based on content similarity: {int(similarity*100)}%'
            except:
                marks = 0
                feedback = 'Could not evaluate answer'

        return {
            'question': question['question'],
            'type': question['type'],
            'user_answer': user_answer[:200] + '...' if len(user_answer) > 200 else user_answer,
            'correct_answer': question['correct_answer'][:200] + '...' if len(question['correct_answer']) > 200 else question['correct_answer'],
            'marks_possible': question['marks'],
            'marks_earned': marks,
            'feedback': feedback
        }
