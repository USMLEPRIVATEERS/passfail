#!/usr/bin/env python3
"""
Script to split Reddit posts into categories based on PASS/FAIL mentions
"""

import re
from typing import List, Dict, Tuple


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


def check_pass_mention(text: str) -> bool:
    """Check if text mentions PASS"""
    # Look for variations of "pass" (but not "passed away", "password", etc.)
    patterns = [
        r'\bpass\b',
        r'\bpassed\b',
        r'\bpassing\b',
        r'\bgot the p\b',
        r'\breceived p\b',
        r'\bget the p\b',
        r'\bP\s*$',  # Just "P" at end of sentence
        r'\bP\b.*score',
        r'\bP\b.*result',
    ]

    text_lower = text.lower()

    for pattern in patterns:
        if re.search(pattern, text_lower):
            # Exclude false positives
            if not re.search(r'pass(word|port|enger|ive|age)', text_lower):
                return True

    return False


def check_fail_mention(text: str) -> bool:
    """Check if text mentions FAIL"""
    patterns = [
        r'\bfail\b',
        r'\bfailed\b',
        r'\bfailing\b',
        r'\bfailure\b',
        r'\bdid not pass\b',
        r'\bdidn\'t pass\b',
        r'\bdidnt pass\b',
    ]

    text_lower = text.lower()

    for pattern in patterns:
        if re.search(pattern, text_lower):
            return True

    return False


def categorize_posts(posts: List[Dict]) -> Dict[str, List[Dict]]:
    """Categorize posts into PASS, FAIL, OTHER, JUST_POST_PASS, JUST_POST_FAIL"""
    categories = {
        'PASS_POSTS': [],
        'FAIL_POSTS': [],
        'OTHER': [],
        'JUST_POST_PASS': [],
        'JUST_POST_FAIL': []
    }

    for post in posts:
        # Check entire post (content + comments)
        has_pass_all = check_pass_mention(post['all_text'])
        has_fail_all = check_fail_mention(post['all_text'])

        # Check just post content (not comments)
        has_pass_post_only = check_pass_mention(post['post_text_only'])
        has_fail_post_only = check_fail_mention(post['post_text_only'])

        # Categorize for PASS/FAIL/OTHER (including comments)
        if has_pass_all:
            categories['PASS_POSTS'].append(post)
        elif has_fail_all:
            categories['FAIL_POSTS'].append(post)
        else:
            categories['OTHER'].append(post)

        # Categorize for JUST POST (excluding comments)
        if has_pass_post_only:
            categories['JUST_POST_PASS'].append(post)

        if has_fail_post_only:
            categories['JUST_POST_FAIL'].append(post)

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
    print(f"Found {len(posts)} posts")

    print("Categorizing posts...")
    categories = categorize_posts(posts)

    # Print statistics
    print("\n=== Statistics ===")
    print(f"PASS POSTS (with comments): {len(categories['PASS_POSTS'])}")
    print(f"FAIL POSTS (with comments): {len(categories['FAIL_POSTS'])}")
    print(f"OTHER POSTS: {len(categories['OTHER'])}")
    print(f"JUST POST PASS (post only): {len(categories['JUST_POST_PASS'])}")
    print(f"JUST POST FAIL (post only): {len(categories['JUST_POST_FAIL'])}")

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
