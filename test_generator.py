import json
import random
import re


class TestGenerator:
    def __init__(self, ai_engine):
        self.ai_engine = ai_engine

        # Question distribution templates (defaults)
        self.distributions = {
            10: {
                'MCQ': 3, 'Very Short': 2, 'Short(I)': 1, 'Short(II)': 1, 'Long Answer': 0
            },
            25: {
                'MCQ': 8, 'Very Short': 3, 'Short(I)': 2, 'Short(II)': 3, 'Long Answer': 1
            },
            50: {
                'MCQ': 15, 'Very Short': 5, 'Short(I)': 4, 'Short(II)': 4, 'Long Answer': 2
            },
            100: {
                'MCQ': 30, 'Very Short': 10, 'Short(I)': 8, 'Short(II)': 8, 'Long Answer': 4
            }
        }

        self.marks_per_type = {
            'MCQ': 1,
            'Very Short': 1,
            'Short(I)': 2,
            'Short(II)': 3,
            'Long Answer': 5
        }

    def generate_test(self, content, marks):
        """Generate test using default distribution"""
        distribution = self.distributions[marks]
        return self._generate_with_distribution(content, marks, distribution)

    def generate_test_custom(self, content, marks, custom_distribution):
        """Generate test using custom distribution"""
        return self._generate_with_distribution(content, marks, custom_distribution)

    def _generate_with_distribution(self, content, marks, distribution):
        """Internal method to generate test with any distribution"""
        text_chunks = content['text_chunks']
        images = content.get('images', [])
        
        questions = []
        
        # Generate each type of question from RANDOM chunks
        for q_type, count in distribution.items():
            if count > 0:
                type_questions = self.generate_questions_of_type(
                    text_chunks,  # Pass ALL chunks
                    q_type,
                    count,
                    images
                )
                questions.extend(type_questions)
        
        # Shuffle questions
        random.shuffle(questions)
        return {
            'questions': questions,
            'total_marks': marks,
            'distribution': distribution
        }

    def generate_questions_of_type(self, text_chunks, q_type, count, images):
        """Generate questions of specific type from RANDOM chunks"""
        marks = self.marks_per_type[q_type]
        
        # *** FIX 1: Dynamic limits for larger tests ***
        base_max_chars = {'Long Answer': 12000, 'MCQ': 8000, 'Very Short': 10000}.get(q_type, 6000)
        if count > 5: 
            base_max_chars //= 2  # 8 MCQs? Use half the text
        
        formatted_questions = []
        
        for i in range(count):
            # *** FIX 2: RANDOM chunk selection per question ***
            chunk_idx = random.randint(0, max(0, len(text_chunks)-1))
            selected_text = text_chunks[chunk_idx]
            selected_text = selected_text[:base_max_chars]  # Truncate
            
            # Dynamic tokens
            max_tokens_val = min(1200, max(400, 1500 - (len(selected_text) // 6)))
            
            # Create prompt for THIS question only
            if q_type == "MCQ":
                prompt = f"""Based on the following text, generate 1 multiple choice question.
    Each MCQ should have 4 options with exactly one correct answer.

    Text:
    {selected_text}

    Generate exactly 1 MCQ in JSON format as an object with fields:
    question, options (array of 4), correct_answer, explanation"""
            
            elif q_type == "Very Short":
                prompt = f"""Based on the following text, generate 1 very short answer question.
    Answerable in 1-2 words or short phrase.

    Text:
    {selected_text}

    Generate exactly 1 question in JSON format as an object with fields:
    question, correct_answer, keywords"""
            
            elif q_type == "Short(I)":
                prompt = f"""Based on the following text, generate 1 short answer question.
    Requires 2-3 sentences to answer.

    Text:
    {selected_text}

    Generate exactly 1 question in JSON format as an object with fields:
    question, correct_answer, key_points"""
            
            elif q_type == "Short(II)":
                prompt = f"""Based on the following text, generate 1 short answer question.
    Requires 4-5 sentences to answer.

    Text:
    {selected_text}

    Generate exactly 1 question in JSON format as an object with fields:
    question, correct_answer, key_concepts"""
            
            else:  # Long Answer
                prompt = f"""Based on the following text, generate 1 long answer essay question.
    Requires detailed, comprehensive answer of multiple paragraphs.

    Text:
    {selected_text}

    Generate exactly 1 question in JSON format as an object with fields:
    question, correct_answer, key_themes, evaluation_criteria"""
            
            try:
                response = self.ai_engine.generate_text(prompt, max_tokens=max_tokens_val)
                question_data = self.extract_json_single(response)  # Single question
                
                question = {
                    'type': q_type,
                    'marks': marks,
                    'question': question_data.get('question', f'Sample {q_type} question {i+1}'),
                    'correct_answer': question_data.get('correct_answer', f'Sample answer {i+1}')
                }
                
                if q_type == "MCQ":
                    question['options'] = question_data.get('options', [
                        'A) Option 1', 'B) Option 2', 'C) Option 3', 'D) Option 4'
                    ])
                
                # Add image occasionally
                if images and random.random() < 0.2:
                    question['image'] = random.choice(images)
                
                formatted_questions.append(question)
                
            except Exception as e:
                print(f"Error generating {q_type} question {i+1}: {e}")
                formatted_questions.append(self.generate_fallback_question(q_type, marks, i+1))
        
        return formatted_questions


    def generate_questions_of_type(self, text, q_type, count, images):
        marks = self.marks_per_type[q_type]

        # Create prompt for LLM
        if q_type == "MCQ":
            prompt = f"""Based on the following text, generate {count} multiple choice questions.

Each MCQ should have 4 options with exactly one correct answer.

Text:

{text}

Generate exactly {count} MCQs in JSON format as an array of objects with fields:

question, options (array of 4), correct_answer, explanation

Ensure questions test important concepts from the text."""

        elif q_type == "Very Short":
            prompt = f"""Based on the following text, generate {count} very short answer questions.

These should be answerable in 1-2 words or a single short phrase.

Text:

{text}

Generate exactly {count} questions in JSON format as an array with fields:

question, correct_answer, keywords"""

        elif q_type == "Short(I)":
            prompt = f"""Based on the following text, generate {count} short answer questions.

These should require 2-3 sentences to answer.

Text:

{text}

Generate exactly {count} questions in JSON format as an array with fields:

question, correct_answer, key_points"""

        elif q_type == "Short(II)":
            prompt = f"""Based on the following text, generate {count} short answer questions.

These should require 4-5 sentences or a short paragraph to answer.

Text:

{text}

Generate exactly {count} questions in JSON format as an array with fields:

question, correct_answer, key_concepts"""

        else:  # Long Answer
            prompt = f"""Based on the following text, generate {count} long answer essay questions.

These should require detailed, comprehensive answers of multiple paragraphs.

Text:

{text}

Generate exactly {count} questions in JSON format as an array with fields:

question, correct_answer, key_themes, evaluation_criteria"""

        # Generate using LLM
        try:
            response = self.ai_engine.generate_text(prompt, max_tokens=1500)

            # Extract JSON from response
            questions_data = self.extract_json(response, count)

            # Format questions
            formatted_questions = []
            for q_data in questions_data:
                question = {
                    'type': q_type,
                    'marks': marks,
                    'question': q_data.get('question', 'Question not generated'),
                    'correct_answer': q_data.get('correct_answer', 'Answer not provided'),
                }

                if q_type == "MCQ":
                    question['options'] = q_data.get('options', [
                        'A) Option 1', 'B) Option 2', 'C) Option 3', 'D) Option 4'
                    ])

                    # Add image occasionally
                    if images and random.random() < 0.2:
                        question['image'] = random.choice(images)

                formatted_questions.append(question)

            return formatted_questions

        except Exception as e:
            print(f"Error generating {q_type} questions: {e}")
            return self.generate_fallback_questions(q_type, count, marks)

    def extract_json(self, text, expected_count):
        try:
            # Find JSON array in text
            start = text.find('[')
            end = text.rfind(']') + 1

            if start != -1 and end > start:
                json_str = text[start:end]
                data = json.loads(json_str)

                # Ensure we have the right count
                if len(data) < expected_count:
                    while len(data) < expected_count:
                        data.append(data[len(data) % len(data)])

                return data[:expected_count]

        except:
            pass

        return [{'question': f'Question {i+1}', 'correct_answer': 'Answer'}
                for i in range(expected_count)]

    def generate_fallback_questions(self, q_type, count, marks):
        questions = []

        for i in range(count):
            question = {
                'type': q_type,
                'marks': marks,
                'question': f'Sample {q_type} question {i+1}',
                'correct_answer': f'Sample answer for question {i+1}'
            }

            if q_type == "MCQ":
                question['options'] = [
                    f'A) Option 1 for Q{i+1}',
                    f'B) Option 2 for Q{i+1}',
                    f'C) Option 3 for Q{i+1}',
                    f'D) Option 4 for Q{i+1}'
                ]

                question['correct_answer'] = question['options'][0]

            questions.append(question)

        return questions
