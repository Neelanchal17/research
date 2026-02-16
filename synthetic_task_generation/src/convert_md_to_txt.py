#!/usr/bin/env python3
"""Convert markdown question files to individual txt files."""

import os
import re

def split_markdown_to_questions(md_content):
    """Split markdown content into individual questions."""
    # Split by --- separator
    parts = re.split(r'\n---\n', md_content)
    questions = []

    for part in parts:
        part = part.strip()
        if not part or part.startswith('# '):
            # Skip header sections
            if '## Question' in part:
                # Extract from first ## Question
                idx = part.find('## Question')
                part = part[idx:]
            else:
                continue

        # Check if it's a question
        if '## Question' in part or '**Type:**' in part:
            questions.append(part)

    return questions

def convert_question_format(question_text, category, question_num):
    """Convert from markdown format to txt format."""
    # Replace ## Question X: with # Category Question X:
    category_title = category.replace('_', ' ').title()

    # Extract title from ## Question X: Title
    match = re.search(r'## Question \d+:\s*(.+)', question_text)
    if match:
        title = match.group(1).strip()
        new_header = f"# {category_title} Question {question_num}: {title}"
        question_text = re.sub(r'## Question \d+:.+', new_header, question_text, count=1)

    return question_text

def process_directory(round1_dir, round0_dir):
    """Process all markdown files in round1 and convert to round0 format."""

    for topic in os.listdir(round1_dir):
        topic_path = os.path.join(round1_dir, topic)
        if not os.path.isdir(topic_path):
            continue

        for category in os.listdir(topic_path):
            category_path = os.path.join(topic_path, category)
            if not os.path.isdir(category_path):
                continue

            md_file = os.path.join(category_path, 'questions.md')
            if not os.path.exists(md_file):
                continue

            print(f"Processing {topic}/{category}/questions.md")

            with open(md_file, 'r') as f:
                content = f.read()

            questions = split_markdown_to_questions(content)
            print(f"  Found {len(questions)} questions")

            # Get existing question count in round0
            round0_category_path = os.path.join(round0_dir, topic, category)
            os.makedirs(round0_category_path, exist_ok=True)

            existing = [f for f in os.listdir(round0_category_path) if f.startswith('question_') and f.endswith('.txt')]
            start_num = len(existing) + 1

            print(f"  Starting from question_{start_num:02d}.txt")

            for i, q in enumerate(questions):
                q_num = start_num + i
                converted = convert_question_format(q, category, q_num)

                output_file = os.path.join(round0_category_path, f'question_{q_num:02d}.txt')
                with open(output_file, 'w') as f:
                    f.write(converted)
                print(f"    Wrote {output_file}")

if __name__ == '__main__':
    round1_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round1'
    round0_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0'

    process_directory(round1_dir, round0_dir)
    print("Done!")
