#!/usr/bin/env python3
"""
Final categorization script with proper context handling.
"""

import re
from typing import List, Dict, Tuple

def parse_posts(filename: str) -> List[Dict]:
    """Parse the Reddit posts file."""
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()

    # Find all post markers
    post_pattern = r'Post (\d+):'
    matches = list(re.finditer(post_pattern, content))

    posts = []
    for i, match in enumerate(matches):
        post_num = int(match.group(1))
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        post_content = content[start:end].strip()

        # Parse the post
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

        # Extract fields
        in_content = False
        in_comments = False
        content_lines = []
        comment_lines = []

        for line in lines[1:]:  # Skip first line which is "Post X:"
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

    # Exclude conditional/anxiety phrases
    exclude_patterns = [
        r'hope.*pass', r'wish.*pass', r'if.*pass',
        r'terrified', r'scared', r'afraid', r'worried', r'anxiety'
    ]

    # Strong pass indicators (must be definitive)
    pass_patterns = [
        r'\bgot the p\b',
        r'\bi passed\b',
        r'\bjust passed\b',
        r'\bfinally passed\b',
        r'\bpassed step\b',
        r'\bpassed this\b',
        r'\bpassed today\b',
        r'passed!',
        r'passed\.',
    ]

    for pattern in pass_patterns:
        matches = list(re.finditer(pattern, text_lower))
        for match in matches:
            # Get larger context
            start = max(0, match.start() - 100)
            end = min(len(text_lower), match.end() + 50)
            context = text_lower[start:end]

            # Check if it's not in an anxiety/conditional context
            is_excluded = any(re.search(ep, context) for ep in exclude_patterns)
            if not is_excluded:
                return True

    return False

def has_actual_fail(text: str) -> bool:
    """Check if text contains an ACTUAL fail result."""
    text_lower = text.lower()

    # Exclude fear/anxiety phrases (must check context carefully)
    exclude_patterns = [
        r'terrified.*fail',
        r'scared.*fail',
        r'afraid.*fail',
        r'feel like.*fail',
        r'think.*fail',
        r'if.*fail',
        r'gonna fail',
        r'going to fail',
        r'convinced.*fail',
    ]

    # Strong fail indicators
    fail_patterns = [
        r'\bi failed step',
        r'\bfailed step 1\b',
        r'\bfailed step\b',
        r'failed!',
        r'failed\.',
    ]

    for pattern in fail_patterns:
        matches = list(re.finditer(pattern, text_lower))
        for match in matches:
            # Get context
            start = max(0, match.start() - 100)
            end = min(len(text_lower), match.end() + 50)
            context = text_lower[start:end]

            # Check if it's not in a fear/anxiety context
            is_excluded = any(re.search(ep, context) for ep in exclude_patterns)
            if not is_excluded:
                return True

    return False

def categorize_post(post: Dict) -> Tuple[bool, bool, bool, bool, bool]:
    """
    Categorize a post with proper priority:
    1. If POST itself has pass/fail, that takes precedence
    2. Otherwise check comments
    """
    title = post['title']
    content = post['content']
    comments = post['comments']

    # POST only (title + content, no comments)
    post_text = f"{title} {content}"

    # Check post only
    post_has_pass = has_actual_pass(post_text)
    post_has_fail = has_actual_fail(post_text)

    # Check comments only
    comments_has_pass = has_actual_pass(comments)
    comments_has_fail = has_actual_fail(comments)

    # JUST_POST categories (only post itself)
    is_just_post_pass = post_has_pass
    is_just_post_fail = post_has_fail

    # Main categories with priority logic:
    # If post mentions pass or fail, that takes precedence
    # Otherwise, use comments
    is_pass_posts = False
    is_fail_posts = False
    is_other = False

    if post_has_pass:
        # Post itself mentions pass
        is_pass_posts = True
    elif post_has_fail:
        # Post itself mentions fail
        is_fail_posts = True
    elif comments_has_pass:
        # Post doesn't mention pass/fail, but comments have pass
        is_pass_posts = True
    elif comments_has_fail:
        # Post doesn't mention pass/fail, but comments have fail
        is_fail_posts = True
    else:
        # Neither post nor comments have pass/fail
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
        # Truncate very long comments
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

    # Categorize all posts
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

    # Print summary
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

    # Show examples
    print("\n" + "="*60)
    print("EXAMPLES FROM EACH CATEGORY:")
    print("="*60)

    if pass_posts:
        print(f"\nPASS_POSTS (first 5 examples):")
        for post in pass_posts[:5]:
            snippet = post['content'][:100] + "..." if len(post['content']) > 100 else post['content']
            print(f"  - Post {post['number']}: {post['title']}")
            print(f"    Snippet: {snippet}")

    if fail_posts:
        print(f"\nFAIL_POSTS (first 5 examples):")
        for post in fail_posts[:5]:
            snippet = post['content'][:100] + "..." if len(post['content']) > 100 else post['content']
            print(f"  - Post {post['number']}: {post['title']}")
            print(f"    Snippet: {snippet}")

    if other_posts:
        print(f"\nOTHER (first 5 examples):")
        for post in other_posts[:5]:
            snippet = post['content'][:100] + "..." if len(post['content']) > 100 else post['content']
            print(f"  - Post {post['number']}: {post['title']}")
            print(f"    Snippet: {snippet}")

if __name__ == "__main__":
    main()
