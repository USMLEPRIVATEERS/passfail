#!/usr/bin/env python3
"""
Best categorization script with comprehensive pattern matching.
"""

import re
from typing import List, Dict, Tuple

def parse_posts(filename: str) -> List[Dict]:
    """Parse the Reddit posts file."""
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()

    post_pattern = r'Post (\d+):'
    matches = list(re.finditer(post_pattern, content))

    posts = []
    for i, match in enumerate(matches):
        post_num = int(match.group(1))
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        post_content = content[start:end].strip()

        lines = post_content.split('\n')
        post = {
            'number': post_num,
            'link': '',
            'title': '',
            'date': '',
            'subreddit': '',
            'content': '',
            'comments': ''
        }

        in_content = False
        in_comments = False
        content_lines = []
        comment_lines = []

        for line in lines[1:]:
            stripped = line.strip()
            if stripped.startswith('Link:'):
                post['link'] = stripped.split('Link:', 1)[1].strip()
            elif stripped.startswith('Title:'):
                post['title'] = stripped.split('Title:', 1)[1].strip()
            elif stripped.startswith('Date:'):
                post['date'] = stripped.split('Date:', 1)[1].strip()
            elif stripped.startswith('Subreddit:'):
                post['subreddit'] = stripped.split('Subreddit:', 1)[1].strip()
            elif stripped.startswith('Content:'):
                in_content = True
                in_comments = False
                content_part = stripped.split('Content:', 1)[1].strip()
                if content_part:
                    content_lines.append(content_part)
            elif stripped.startswith('Comments:'):
                in_content = False
                in_comments = True
            elif in_content and not in_comments and stripped:
                content_lines.append(stripped)
            elif in_comments and stripped:
                comment_lines.append(stripped)

        post['content'] = ' '.join(content_lines)
        post['comments'] = ' '.join(comment_lines)
        posts.append(post)

    return posts

def has_actual_pass(text: str) -> bool:
    """Check if text contains an ACTUAL pass result."""
    text_lower = text.lower()

    # First check for anxiety/fear phrases that would disqualify
    anxiety_phrases = [
        'hope i pass', 'hope to pass', 'hope we pass',
        'if i pass', 'will i pass', 'can i pass',
        'should i pass', 'would i pass',
        'chance.*pass', 'afraid.*pass',
        'scared.*pass', 'terrified', 'worried'
    ]

    # Check for pass indicators
    # More comprehensive list
    pass_patterns = [
        # Strong indicators
        r'\bgot the p\b',
        r'\bi passed\b',
        r'\bjust passed\b',
        r'\bfinally passed\b',
        r'\bwe passed\b',
        r'\bhe passed\b',
        r'\bshe passed\b',
        r'\bthey passed\b',
        r'\byou passed\b',
        # Title patterns (often start with PASSED)
        r'^passed\b',  # Start of text
        r'\bpassed step\b',
        r'\bpassed this\b',
        r'\bpassed today\b',
        r'\bpassed yesterday\b',
        r'\bpassed!\b',
        r'\bpassed\.\b',
        r'\bpassed with\b',
        r'\bpassed after\b',
        # Other variations
        r'fail.*pass',  # "fail -> pass" stories
        r'passed on my',
    ]

    for pattern in pass_patterns:
        matches = list(re.finditer(pattern, text_lower))
        for match in matches:
            # Get context
            start = max(0, match.start() - 100)
            end = min(len(text_lower), match.end() + 100)
            context = text_lower[start:end]

            # Check if it's anxiety/conditional
            is_anxiety = any(re.search(ap, context) for ap in anxiety_phrases)
            if not is_anxiety:
                return True

    return False

def has_actual_fail(text: str) -> bool:
    """Check if text contains an ACTUAL fail result."""
    text_lower = text.lower()

    # Exclude fear phrases
    exclude_patterns = [
        r'terrified.*fail',
        r'scared.*fail',
        r'afraid.*fail',
        r'feel like.*fail',
        r'think.*fail',
        r'if i fail',
        r'will i fail',
        r'gonna fail',
        r'going to fail',
        r'convinced.*fail',
    ]

    # Fail patterns
    fail_patterns = [
        r'\bi failed\b',
        r'\bfailed step',
        r'\bfailed!',
        r'\bfailed\.',
        r'^failed\b',  # Start of text
        r'\bfailed after\b',
        r'\bfailed my\b',
    ]

    for pattern in fail_patterns:
        matches = list(re.finditer(pattern, text_lower))
        for match in matches:
            start = max(0, match.start() - 100)
            end = min(len(text_lower), match.end() + 100)
            context = text_lower[start:end]

            is_excluded = any(re.search(ep, context) for ep in exclude_patterns)
            if not is_excluded:
                return True

    return False

def categorize_post(post: Dict) -> Tuple[bool, bool, bool, bool, bool]:
    """Categorize a post."""
    title = post['title']
    content = post['content']
    comments = post['comments']

    # POST only
    post_text = f"{title} {content}"

    # Check post
    post_has_pass = has_actual_pass(post_text)
    post_has_fail = has_actual_fail(post_text)

    # Check comments
    comments_has_pass = has_actual_pass(comments)
    comments_has_fail = has_actual_fail(comments)

    # JUST_POST categories
    is_just_post_pass = post_has_pass
    is_just_post_fail = post_has_fail

    # Main categories with priority
    is_pass_posts = False
    is_fail_posts = False
    is_other = False

    if post_has_pass:
        is_pass_posts = True
    elif post_has_fail:
        is_fail_posts = True
    elif comments_has_pass:
        is_pass_posts = True
    elif comments_has_fail:
        is_fail_posts = True
    else:
        is_other = True

    return is_pass_posts, is_fail_posts, is_other, is_just_post_pass, is_just_post_fail

def format_post(post: Dict) -> str:
    """Format a post for output."""
    text = f"Post {post['number']}:\n"
    text += f"    Link: {post['link']}\n"
    text += f"    Title: {post['title']}\n"
    text += f"    Date: {post['date']}\n"
    text += f"    Subreddit: {post['subreddit']}\n\n"
    text += f"    Content: {post['content']}\n"
    if post['comments']:
        comments = post['comments'][:1500]
        if len(post['comments']) > 1500:
            comments += "..."
        text += f"    Comments: {comments}\n"
    text += "\n\n"
    return text

def main():
    input_file = "/home/user/passfail/Reddit_Posts_failed_11.2025.txt"
    output_dir = "/home/user/passfail"

    print("Parsing posts...")
    posts = parse_posts(input_file)
    print(f"Found {len(posts)} posts")

    pass_posts = []
    fail_posts = []
    other_posts = []
    just_post_pass = []
    just_post_fail = []

    for post in posts:
        is_pass, is_fail, is_other, is_jpp, is_jpf = categorize_post(post)

        if is_pass:
            pass_posts.append(post)
        if is_fail:
            fail_posts.append(post)
        if is_other:
            other_posts.append(post)
        if is_jpp:
            just_post_pass.append(post)
        if is_jpf:
            just_post_fail.append(post)

    # Write files
    with open(f"{output_dir}/PASS_POSTS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total PASS posts (post or comments mention actual pass): {len(pass_posts)}\n\n")
        for post in pass_posts:
            f.write(format_post(post))

    with open(f"{output_dir}/FAIL_POSTS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total FAIL posts (post or comments mention actual fail): {len(fail_posts)}\n\n")
        for post in fail_posts:
            f.write(format_post(post))

    with open(f"{output_dir}/OTHER.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total OTHER posts (anxiety, questions, study tips, waiting): {len(other_posts)}\n\n")
        for post in other_posts:
            f.write(format_post(post))

    with open(f"{output_dir}/JUST_POST_PASS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total posts where POST ITSELF mentions actual pass: {len(just_post_pass)}\n\n")
        for post in just_post_pass:
            f.write(format_post(post))

    with open(f"{output_dir}/JUST_POST_FAIL.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total posts where POST ITSELF mentions actual fail: {len(just_post_fail)}\n\n")
        for post in just_post_fail:
            f.write(format_post(post))

    print("\n" + "="*60)
    print("CATEGORIZATION COMPLETE")
    print("="*60)
    print(f"PASS_POSTS.txt: {len(pass_posts)} posts")
    print(f"FAIL_POSTS.txt: {len(fail_posts)} posts")
    print(f"OTHER.txt: {len(other_posts)} posts")
    print(f"JUST_POST_PASS.txt: {len(just_post_pass)} posts")
    print(f"JUST_POST_FAIL.txt: {len(just_post_fail)} posts")
    print(f"Total: {len(pass_posts) + len(fail_posts) + len(other_posts)} posts")
    print("="*60)

    print("\n" + "="*60)
    print("EXAMPLES FROM EACH CATEGORY:")
    print("="*60)

    if pass_posts:
        print(f"\nPASS_POSTS (first 5 examples):")
        for post in pass_posts[:5]:
            print(f"  - Post {post['number']}: {post['title']}")

    if fail_posts:
        print(f"\nFAIL_POSTS (first 5 examples):")
        for post in fail_posts[:5]:
            print(f"  - Post {post['number']}: {post['title']}")

    if other_posts:
        print(f"\nOTHER (first 5 examples):")
        for post in other_posts[:5]:
            print(f"  - Post {post['number']}: {post['title']}")

if __name__ == "__main__":
    main()
