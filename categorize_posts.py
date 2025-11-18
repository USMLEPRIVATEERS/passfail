#!/usr/bin/env python3
"""
Script to categorize Reddit posts about Step 1 exam results.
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

def categorize_post(post: Dict) -> Tuple[str, str, str, str, str]:
    """
    Categorize a post based on content understanding.
    Returns tuple of (pass_posts, fail_posts, other, just_post_pass, just_post_fail)
    Each element is either the post number or empty string.
    """
    title_lower = post['title'].lower()
    content_lower = post['content'].lower()
    comments_lower = post['comments'].lower()

    # Combine for full text search
    full_text_lower = f"{title_lower} {content_lower} {comments_lower}"

    # Check for ACTUAL pass results (not hopes/fears)
    pass_indicators = [
        r'\bpassed\b',
        r'\bgot the p\b',
        r'\breceived.*pass',
        r'\bpass\b.*\bresult',
        r'\bpassing\b.*\btoday',
        r'\bpassed step',
        r'\bpassed this',
        r'\bi passed',
        r'\bwe passed',
        r'\bjust passed',
        r'\bfinally passed',
        r'fail.*pass',  # For "fail -> pass" stories
        r'failed.*passed',  # For retake success stories
    ]

    # Check for ACTUAL fail results (not fears)
    fail_indicators = [
        r'\bi failed step',
        r'\bfailed step 1\b',
        r'\bfailed step\b',
        r'\bgot.*fail',
        r'\breceived.*fail',
        r'\bdid not pass\b',
        r'\bdidn\'t pass\b',
        r'failed!',
        r'failed\?',
        r'\bfail\b.*\bresult',
    ]

    # Check for anxiety/fear/hope (NOT actual results)
    anxiety_indicators = [
        r'\bterrified.*fail',
        r'\bscared.*fail',
        r'\bafraid.*fail',
        r'\bfeel.*fail',
        r'\bthink.*fail',
        r'\bhope.*pass',
        r'\bwill.*pass',
        r'\bcan.*pass',
        r'\bshould.*pass',
        r'\bconvinced.*fail',
        r'\bworried',
        r'\banxiety',
        r'\bnervous',
        r'\buncertain',
    ]

    # Check POST ONLY (title and content, not comments)
    post_only_text = f"{title_lower} {content_lower}"

    # Determine if POST itself has pass/fail
    post_has_pass = False
    post_has_fail = False

    # Check for pass in post
    for pattern in pass_indicators:
        if re.search(pattern, post_only_text):
            # Make sure it's not just anxiety
            is_anxiety = False
            for anxiety_pattern in anxiety_indicators:
                if re.search(anxiety_pattern, post_only_text):
                    is_anxiety = True
                    break

            # Check for specific pass confirmation phrases
            if (re.search(r'\bgot the p\b', post_only_text) or
                re.search(r'\bi passed\b', post_only_text) or
                re.search(r'\bjust passed\b', post_only_text) or
                re.search(r'\bfinally passed\b', post_only_text) or
                re.search(r'\bpassed step\b', post_only_text) or
                'passed!' in post_only_text or
                'passed.' in post_only_text or
                (re.search(r'\bpassed\b', post_only_text) and
                 not re.search(r'\bhope.*passed\b', post_only_text) and
                 not re.search(r'\bif.*passed\b', post_only_text) and
                 not re.search(r'\bwould.*passed\b', post_only_text))):
                post_has_pass = True
                break

    # Check for fail in post
    for pattern in fail_indicators:
        if re.search(pattern, post_only_text):
            # Make sure it's not just anxiety
            if (re.search(r'\bi failed\b', post_only_text) or
                re.search(r'\bfailed step\b', post_only_text) or
                'failed!' in post_only_text or
                'failed.' in post_only_text or
                'failed?' in post_only_text):
                # But exclude if it's about someone else or past tense in context
                if not (re.search(r'terrified.*failed', post_only_text) or
                        re.search(r'scared.*failed', post_only_text) or
                        re.search(r'feel.*failed', post_only_text) or
                        re.search(r'think.*failed', post_only_text)):
                    post_has_fail = True
                    break

    # Check FULL TEXT (including comments) for pass/fail
    full_has_pass = False
    full_has_fail = False

    # Check for pass anywhere (post or comments)
    for pattern in pass_indicators:
        if re.search(pattern, full_text_lower):
            # Confirm it's actual pass, not anxiety
            if (re.search(r'\bgot the p\b', full_text_lower) or
                re.search(r'\bi passed\b', full_text_lower) or
                re.search(r'\bjust passed\b', full_text_lower) or
                re.search(r'\bfinally passed\b', full_text_lower) or
                re.search(r'\bpassed step\b', full_text_lower) or
                'passed!' in full_text_lower or
                'passed.' in full_text_lower or
                re.search(r'\byou passed\b', full_text_lower) or
                re.search(r'\bhe passed\b', full_text_lower) or
                re.search(r'\bshe passed\b', full_text_lower) or
                re.search(r'\bwe passed\b', full_text_lower) or
                re.search(r'\bthey passed\b', full_text_lower)):
                full_has_pass = True
                break

    # Check for fail anywhere (post or comments)
    for pattern in fail_indicators:
        if re.search(pattern, full_text_lower):
            if (re.search(r'\bi failed\b', full_text_lower) or
                re.search(r'\bfailed step\b', full_text_lower) or
                'failed!' in full_text_lower or
                'failed.' in full_text_lower):
                # Exclude anxiety
                if not (re.search(r'terrified.*failed', full_text_lower) or
                        re.search(r'scared.*failed', full_text_lower) or
                        re.search(r'feel.*failed', full_text_lower) or
                        re.search(r'think.*failed', full_text_lower) or
                        re.search(r'convinced.*failed', full_text_lower)):
                    full_has_fail = True
                    break

    # Categorize
    pass_posts = ""
    fail_posts = ""
    other = ""
    just_post_pass = ""
    just_post_fail = ""

    # JUST_POST categories
    if post_has_pass:
        just_post_pass = f"Post {post['number']}"
    if post_has_fail:
        just_post_fail = f"Post {post['number']}"

    # Main categories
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
            post_text += f"    Comments:\n      {post['comments'][:500]}...\n"  # Truncate long comments
        post_text += "\n\n"

        if pass_p:
            pass_posts_list.append(post_text)
        if fail_p:
            fail_posts_list.append(post_text)
        if other_p:
            other_list.append(post_text)
        if jpp:
            just_post_pass_list.append(post_text)
        if jpf:
            just_post_fail_list.append(post_text)

    # Write to files
    with open(f"{output_dir}/PASS_POSTS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total PASS posts (post or comments mention actual pass): {len(pass_posts_list)}\n\n")
        f.writelines(pass_posts_list)

    with open(f"{output_dir}/FAIL_POSTS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total FAIL posts (post or comments mention actual fail): {len(fail_posts_list)}\n\n")
        f.writelines(fail_posts_list)

    with open(f"{output_dir}/OTHER.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total OTHER posts (anxiety, questions, study tips, waiting): {len(other_list)}\n\n")
        f.writelines(other_list)

    with open(f"{output_dir}/JUST_POST_PASS.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total posts where POST ITSELF mentions actual pass: {len(just_post_pass_list)}\n\n")
        f.writelines(just_post_pass_list)

    with open(f"{output_dir}/JUST_POST_FAIL.txt", 'w', encoding='utf-8') as f:
        f.write(f"Total posts where POST ITSELF mentions actual fail: {len(just_post_fail_list)}\n\n")
        f.writelines(just_post_fail_list)

    return len(pass_posts_list), len(fail_posts_list), len(other_list), len(just_post_pass_list), len(just_post_fail_list)

def main():
    input_file = "/home/user/passfail/Reddit_Posts_failed_11.2025.txt"
    output_dir = "/home/user/passfail"

    print("Parsing posts...")
    posts = parse_posts(input_file)
    print(f"Found {len(posts)} posts")

    print("\nCategorizing posts...")
    pass_count, fail_count, other_count, jpp_count, jpf_count = write_categorized_posts(posts, output_dir)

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

if __name__ == "__main__":
    main()
