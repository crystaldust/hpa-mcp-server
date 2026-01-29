from urllib.parse import urlparse


def get_duration_secs(duration_str):
    parts = duration_str.split('.')
    total_secs = 0
    num_parts = len(parts)

    for i in range(num_parts):
        exp = num_parts - 1 - i
        val = int(parts[i])
        total_secs += val * pow(60, exp)
    return total_secs

def guard_file_name(original_file_name):
    # File name should not contain slash or other invalid chars(for windows).
    # It should either contain leading or tailing spaces, because they will be ignored
    # when creating files or folder(at least on windows), leading to name mismatch.
    safe_file_name = (original_file_name.replace('/', '_')
                      .replace(':', '_')
                      .replace('?', '_')
                      .replace('|', '_')
                      .replace('"', '_')
                      .replace("'", '_')
                      .lstrip().rstrip())
    return safe_file_name


def get_real_url(current_url, href):
    if href.startswith('http'):
        # href is the real url
        return href

    if not href.startswith('/'):
        # href not starts with /, it's a relative path
        return current_url + '/' + href

    # href starts with /, it's an absolute path, which is relative to the website root
    o = urlparse(current_url)
    return f'{o.scheme}://{o.netloc}{href}'  # notice that href start with /
