#!/usr/bin/env python3
"""
Improved script to categorize Reddit posts about Step 1 exam results.
Reads posts from Reddit_Posts_failed_11.2025.txt and categorizes them into 5 files.
"""

import re
from typing import List, Dict, Tuple

def parse_posts(filename: str) -> List[Dict]:
    """Parse the Reddit posts file and extract individual posts with their content and comments."""
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split by "Post X:" pattern
    post_sections = re.split(r'\n\nPost \d+:', content)

    posts = []
    for i, section in enumerate(post_sections[1:], 1):  # Skip first empty section
        lines = section.strip().split('\n')
        post = {
            'number': i,
            'link': '',
            'title': '',
            'date': '',
            'subreddit': '',
            'content': '',
            'comments': '',
            'full_text': section
        }

        # Extract structured data
        in_content = False
        in_comments = False
        content_lines = []
        comment_lines = []

        for line in lines:
            if line.strip().startswith('Link:'):
                post['link'] = line.split('Link:', 1)[1].strip()
            elif line.strip().startswith('Title:'):
                post['title'] = line.split('Title:', 1)[1].strip()
            elif line.strip().startswith('Date:'):
                post['date'] = line.split('Date:', 1)[1].strip()
            elif line.strip().startswith('Subreddit:'):
                post['subreddit'] = line.split('Subreddit:', 1)[1].strip()
            elif line.strip().startswith('Content:'):
                in_content = True
                in_comments = False
                content_part = line.split('Content:', 1)[1].strip()
                if content_part:
                    content_lines.append(content_part)
            elif line.strip().startswith('Comments:'):
                in_content = False
                in_comments = True
            elif in_content and not in_comments:
                content_lines.append(line.strip())
            elif in_comments:
                comment_lines.append(line.strip())

        post['content'] = ' '.join(content_lines)
        post['comments'] = ' '.join(comment_lines)
        posts.append(post)

    return posts

def has_actual_pass(text: str) -> bool:
    """Check if text contains an ACTUAL pass result (not just hope/fear)."""
    text_lower = text.lower()

    # Exclude anxiety phrases first
    anxiety_phrases = [
        'hope i pass', 'hope we pass', 'hope to pass', 'will i pass',
        'can i pass', 'should i pass', 'if i pass', 'terrified',
        'scared', 'afraid', 'worried', 'anxiety', 'nervous'
    ]

    # Strong pass indicators
    strong_pass_patterns = [
        r'\bgot the p\b',
        r'\bi passed\b',
        r'\bjust passed\b',
        r'\bfinally passed\b',
        r'\bpassed step\b',
        r'\bpassed this\b',
        r'\bpassed today\b',
        r'passed!',
        r'passed\.',
        r'\bhe passed\b',
        r'\bshe passed\b',
        r'\bthey passed\b',
        r'\byou passed\b',
        r'\bwe passed\b',
    ]

    for pattern in strong_pass_patterns:
        if re.search(pattern, text_lower):
            # Make sure it's not negated or conditional
            match = re.search(pattern, text_lower)
            context = text_lower[max(0, match.start()-50):match.end()+50]

            # Check if it's anxiety-related
            is_anxiety = any(phrase in context for phrase in anxiety_phrases)
            if not is_anxiety:
                return True

    return False

def has_actual_fail(text: str) -> bool:
    """Check if text contains an ACTUAL fail result (not just fear)."""
    text_lower = text.lower()

    # Strong fail indicators
    strong_fail_patterns = [
        r'\bi failed step',
        r'\bfailed step 1\b',
        r'\bfailed step\b',
        r'failed!',
        r'failed\.',
        r'failed\?',
        r'\bgot.*fail',
        r'\breceived.*fail',
        r'\bdid not pass\b',
        r'\bdidn\'t pass\b',
    ]

    # Exclude anxiety/fear phrases
    fear_patterns = [
        r'terrified.*fail',
        r'scared.*fail',
        r'afraid.*fail',
        r'feel like.*fail',
        r'feel.*i fail',
        r'think.*i fail',
        r'if i fail',
        r'will i fail',
        r'gonna fail',
        r'going to fail',
    ]

    for pattern in strong_fail_patterns:
        match = re.search(pattern, text_lower)
        if match:
            # Get context around the match
            context = text_lower[max(0, match.start()-50):match.end()+50]

            # Check if it's just fear/anxiety
            is_fear = any(re.search(fp, context) for fp in fear_patterns)
            if not is_fear:
                return True

    return False

def categorize_post(post: Dict) -> Tuple[str, str, str, str, str]:
    """
    Categorize a post based on content understanding.
    Returns tuple of (pass_posts, fail_posts, other, just_post_pass, just_post_fail)
    Each element is either the post number or empty string.
    """
    title_lower = post['title'].lower()
    content_lower = post['content'].lower()
    comments_lower = post['comments'].lower()

    # POST ONLY (title + content)
    post_text = f"{title_lower} {content_lower}"

    # FULL TEXT (post + comments)
    full_text = f"{title_lower} {content_lower} {comments_lower}"

    # Check POST only for pass/fail
    post_has_pass = has_actual_pass(post_text)
    post_has_fail = has_actual_fail(post_text)

    # Check FULL TEXT for pass/fail
    full_has_pass = has_actual_pass(full_text)
    full_has_fail = has_actual_fail(full_text)

    # Categorize
    pass_posts = ""
    fail_posts = ""
    other = ""
    just_post_pass = ""
    just_post_fail = ""

    # JUST_POST categories (only if post itself, not comments)
    if post_has_pass:
        just_post_pass = f"Post {post['number']}"
    if post_has_fail:
        just_post_fail = f"Post {post['number']}"

    # Main categories (post OR comments)
    if full_has_pass:
        pass_posts = f"Post {post['number']}"
    elif full_has_fail:
        fail_posts = f"Post {post['number']}"
    else:
        other = f"Post {post['number']}"

    return pass_posts, fail_posts, other, just_post_pass, just_post_fail

def write_categorized_posts(posts: List[Dict], output_dir: str):
    """Write posts to their respective category files."""
    pass_posts_list = []
    fail_posts_list = []
    other_list = []
    just_post_pass_list = []
    just_post_fail_list = []

    for post in posts:
        pass_p, fail_p, other_p, jpp, jpf = categorize_post(post)

        post_text = f"Post {post['number']}:\n"
        post_text += f"    Link: {post['link']}\n"
        post_text += f"    Title: {post['title']}\n"
        post_text += f"    Date: {post['date']}\n"
        post_text += f"    Subreddit: {post['subreddit']}\n"
        post_text += f"    \n"
        post_text += f"    Content: {post['content']}\n"
        if post['comments']:
            post_text += f"    Comments: {post['comments'][:1000]}...\n"  # Show more comments
        post_text += "\n\n"

        if pass_p:
            pass_posts_list.append((post['number'], post_text))
        if fail_p:
            fail_posts_list.append((post['number'], post_text))
        if other_p:
            other_list.append((post['number'], post_text))
        if jpp:
            just_post_pass_list.append((post['number'], post_text))
        if jpf:
            just_post_fail_list.append((post['number'], post_text))

    # Write to files
    with open(f"{output_dir}/PASS_POSTS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total PASS posts (post or comments mention actual pass): {len(pass_posts_list)}\n\n")
        f.writelines([text for _, text in pass_posts_list])

    with open(f"{output_dir}/FAIL_POSTS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total FAIL posts (post or comments mention actual fail): {len(fail_posts_list)}\n\n")
        f.writelines([text for _, text in fail_posts_list])

    with open(f"{output_dir}/OTHER.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total OTHER posts (anxiety, questions, study tips, waiting): {len(other_list)}\n\n")
        f.writelines([text for _, text in other_list])

    with open(f"{output_dir}/JUST_POST_PASS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total posts where POST ITSELF mentions actual pass: {len(just_post_pass_list)}\n\n")
        f.writelines([text for _, text in just_post_pass_list])

    with open(f"{output_dir}/JUST_POST_FAIL.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total posts where POST ITSELF mentions actual fail: {len(just_post_fail_list)}\n\n")
        f.writelines([text for _, text in just_post_fail_list])

    return (len(pass_posts_list), len(fail_posts_list), len(other_list),
            len(just_post_pass_list), len(just_post_fail_list),
            pass_posts_list, fail_posts_list, other_list,
            just_post_pass_list, just_post_fail_list)

def main():
    input_file = "/home/user/passfail/Reddit_Posts_failed_11.2025.txt"
    output_dir = "/home/user/passfail"

    print("Parsing posts...")
    posts = parse_posts(input_file)
    print(f"Found {len(posts)} posts")

    print("\nCategorizing posts...")
    (pass_count, fail_count, other_count, jpp_count, jpf_count,
     pass_list, fail_list, other_list, jpp_list, jpf_list) = write_categorized_posts(posts, output_dir)

    print("\n" + "="*60)
    print("CATEGORIZATION COMPLETE")
    print("="*60)
    print(f"PASS_POSTS.txt: {pass_count} posts")
    print(f"FAIL_POSTS.txt: {fail_count} posts")
    print(f"OTHER.txt: {other_count} posts")
    print(f"JUST_POST_PASS.txt: {jpp_count} posts")
    print(f"JUST_POST_FAIL.txt: {jpf_count} posts")
    print(f"Total: {pass_count + fail_count + other_count} posts processed")
    print("="*60)

    # Print some examples
    print("\n" + "="*60)
    print("EXAMPLES FROM EACH CATEGORY:")
    print("="*60)

    if pass_list:
        print(f"\nPASS_POSTS (first 3 examples):")
        for i, (num, _) in enumerate(pass_list[:3]):
            print(f"  - Post {num}: {posts[num-1]['title']}")

    if fail_list:
        print(f"\nFAIL_POSTS (first 3 examples):")
        for i, (num, _) in enumerate(fail_list[:3]):
            print(f"  - Post {num}: {posts[num-1]['title']}")

    if other_list:
        print(f"\nOTHER (first 3 examples):")
        for i, (num, _) in enumerate(other_list[:3]):
            print(f"  - Post {num}: {posts[num-1]['title']}")

    if jpp_list:
        print(f"\nJUST_POST_PASS (first 3 examples):")
        for i, (num, _) in enumerate(jpp_list[:3]):
            print(f"  - Post {num}: {posts[num-1]['title']}")

    if jpf_list:
        print(f"\nJUST_POST_FAIL (first 3 examples):")
        for i, (num, _) in enumerate(jpf_list[:3]):
            print(f"  - Post {num}: {posts[num-1]['title']}")

if __name__ == "__main__":
    main()
