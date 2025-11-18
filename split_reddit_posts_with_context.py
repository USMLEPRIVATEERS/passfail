#!/usr/bin/env python3
"""
Script to split Reddit posts with CONTEXT UNDERSTANDING
Only categorizes as PASS/FAIL if the person ACTUALLY received results
"""

import re
from typing import List, Dict, Tuple
import anthropic
import os


def read_file(filepath: str) -> str:
    """Read the entire file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()


def parse_posts(content: str) -> List[Dict]:
    """Parse the content into individual posts"""
    posts = []

    # Split by "Post X:" pattern
    post_pattern = r'Post \d+:'
    post_splits = re.split(post_pattern, content)

    # Skip the first split (empty or header)
    for i, post_content in enumerate(post_splits[1:], 1):
        # Find where comments start
        comments_match = re.search(r'Comments:', post_content)

        if comments_match:
            post_text = post_content[:comments_match.start()].strip()
            comments_text = post_content[comments_match.start():].strip()
        else:
            post_text = post_content.strip()
            comments_text = ""

        # Extract title
        title_match = re.search(r'Title: (.+)', post_text)
        title = title_match.group(1).strip() if title_match else ""

        # Extract content
        content_match = re.search(r'Content: (.+?)(?=Comments:|$)', post_text, re.DOTALL)
        post_body = content_match.group(1).strip() if content_match else ""

        posts.append({
            'number': i,
            'full_text': f"Post {i}:\n{post_content}",
            'title': title,
            'post_content': post_body,
            'post_text_only': post_text,
            'comments': comments_text,
            'all_text': post_text + "\n" + comments_text
        })

    return posts


def analyze_post_with_llm(post: Dict, client) -> Dict:
    """
    Use Claude API to analyze if a post is about actual PASS/FAIL results
    or just anxiety/fear about results
    """

    prompt = f"""Analyze this Reddit post about USMLE Step 1 exam and determine the category:

Title: {post['title']}
Post Content: {post['post_content']}

IMPORTANT INSTRUCTIONS:
- PASS: The person ACTUALLY received their result and PASSED the exam (e.g., "I passed!", "got the P", "received my score and passed")
- FAIL: The person ACTUALLY received their result and FAILED the exam (e.g., "I failed", "got the fail result", "did not pass")
- OTHER: Everything else - anxiety, fear, questions, studying tips, waiting for results, feeling like they failed but haven't received results yet

Also analyze the COMMENTS to see if anyone mentions PASS or FAIL results:
{post['comments'][:500] if post['comments'] else 'No comments'}

Return ONLY ONE of these exact words: PASS, FAIL, or OTHER

Also tell me:
- post_mentions_pass_result: true/false (does the POST itself mention actual PASS result?)
- post_mentions_fail_result: true/false (does the POST itself mention actual FAIL result?)

Format your response as:
CATEGORY: [PASS/FAIL/OTHER]
POST_PASS: [true/false]
POST_FAIL: [true/false]
"""

    try:
        message = client.messages.create(
            model="claude-3-5-haiku-20241022",  # Using Haiku for speed and cost
            max_tokens=100,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )

        response = message.content[0].text.strip()

        # Parse response
        category_match = re.search(r'CATEGORY:\s*(PASS|FAIL|OTHER)', response, re.IGNORECASE)
        post_pass_match = re.search(r'POST_PASS:\s*(true|false)', response, re.IGNORECASE)
        post_fail_match = re.search(r'POST_FAIL:\s*(true|false)', response, re.IGNORECASE)

        category = category_match.group(1).upper() if category_match else "OTHER"
        post_pass = post_pass_match.group(1).lower() == "true" if post_pass_match else False
        post_fail = post_fail_match.group(1).lower() == "true" if post_fail_match else False

        return {
            'category': category,
            'post_pass': post_pass,
            'post_fail': post_fail
        }

    except Exception as e:
        print(f"Error analyzing post {post['number']}: {e}")
        return {
            'category': 'OTHER',
            'post_pass': False,
            'post_fail': False
        }


def categorize_posts_with_llm(posts: List[Dict]) -> Dict[str, List[Dict]]:
    """Categorize posts using Claude API"""

    # Check for API key
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set!")
        print("Please set it with: export ANTHROPIC_API_KEY='your-api-key'")
        exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    categories = {
        'PASS_POSTS': [],
        'FAIL_POSTS': [],
        'OTHER': [],
        'JUST_POST_PASS': [],
        'JUST_POST_FAIL': []
    }

    total = len(posts)
    for idx, post in enumerate(posts, 1):
        print(f"Processing post {idx}/{total}...", end='\r')

        analysis = analyze_post_with_llm(post, client)

        # Categorize based on LLM analysis
        if analysis['category'] == 'PASS':
            categories['PASS_POSTS'].append(post)
        elif analysis['category'] == 'FAIL':
            categories['FAIL_POSTS'].append(post)
        else:
            categories['OTHER'].append(post)

        # Check if POST itself (not comments) mentions results
        if analysis['post_pass']:
            categories['JUST_POST_PASS'].append(post)

        if analysis['post_fail']:
            categories['JUST_POST_FAIL'].append(post)

    print()  # New line after progress
    return categories


def write_category_file(filepath: str, posts: List[Dict], category_name: str):
    """Write posts to a category file"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"=== {category_name} ===\n")
        f.write(f"Total: {len(posts)} posts\n\n")
        f.write("=" * 80 + "\n\n")

        for post in posts:
            f.write(post['full_text'])
            f.write("\n\n" + "=" * 80 + "\n\n")


def main():
    input_file = '/home/user/passfail/Reddit_Posts_failed_11.2025.txt'

    print("Reading file...")
    content = read_file(input_file)

    print("Parsing posts...")
    posts = parse_posts(content)
    print(f"Found {len(posts)} posts\n")

    print("Analyzing posts with AI (this will take a few minutes)...")
    categories = categorize_posts_with_llm(posts)

    # Print statistics
    print("\n=== Statistics ===")
    print(f"PASS POSTS (actual results): {len(categories['PASS_POSTS'])}")
    print(f"FAIL POSTS (actual results): {len(categories['FAIL_POSTS'])}")
    print(f"OTHER POSTS (anxiety/questions/etc): {len(categories['OTHER'])}")
    print(f"JUST POST PASS (in post content): {len(categories['JUST_POST_PASS'])}")
    print(f"JUST POST FAIL (in post content): {len(categories['JUST_POST_FAIL'])}")

    # Write files
    print("\nWriting output files...")
    write_category_file('PASS_POSTS.txt', categories['PASS_POSTS'], 'PASS POSTS')
    print("✓ PASS_POSTS.txt created")

    write_category_file('FAIL_POSTS.txt', categories['FAIL_POSTS'], 'FAIL POSTS')
    print("✓ FAIL_POSTS.txt created")

    write_category_file('OTHER.txt', categories['OTHER'], 'OTHER POSTS')
    print("✓ OTHER.txt created")

    write_category_file('JUST_POST_PASS.txt', categories['JUST_POST_PASS'], 'JUST POST PASS')
    print("✓ JUST_POST_PASS.txt created")

    write_category_file('JUST_POST_FAIL.txt', categories['JUST_POST_FAIL'], 'JUST POST FAIL')
    print("✓ JUST_POST_FAIL.txt created")

    print("\n✅ All files created successfully!")


if __name__ == '__main__':
    main()
