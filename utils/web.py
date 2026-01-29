import os
import shutil
from glob import glob
from os import environ, listdir
from os.path import splitext
from pathlib import Path
from time import sleep

from bs4 import BeautifulSoup
from selenium.common.exceptions import NoSuchElementException, ElementNotInteractableException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

from utils.common import guard_file_name

home = Path.home()

# TODO Make the vars configurable

default_chromedriver_path = f'{home}/Downloads/chromedriver-linux64/chromedriver'
default_chrome_user_dir = f'{home}/.config/chromium'
default_chrome_profile_name = 'Default'
default_download_dir = f'{home}/Downloads/hpa'
default_cert_file_path = f'{home}/Downloads/Request Certificate'
default_res_file_path = f'{home}/Downloads/Course Resources_Attachments'

chromedriver_path = environ.get('CHROME_DRIVER_PATH') or default_chromedriver_path
chrome_user_dir = environ.get('CHROME_USER_DIR') or default_chrome_user_dir
chrome_profile_name = environ.get('CHROME_PROFILE_NAME') or default_chrome_profile_name
download_dir = environ.get('DOWNLOAD_DIR') or default_download_dir
chrome_bin_path = environ.get('CHROME_BIN_PATH')
cert_file_path = environ.get('CERT_FILE_PATH') or default_cert_file_path
res_file_path = environ.get('RES_FILE_PATH') or default_res_file_path
print(chromedriver_path, chrome_user_dir)


def gen_driver_config():
    service = Service(executable_path=chromedriver_path)

    options = Options()
    options.enable_bidi = True
    options.enable_webextensions = True
    options.add_argument(f'--user-data-dir={chrome_user_dir}')
    options.add_argument(f'--profile-directory={chrome_profile_name}')
    options.add_argument('--no-sandbox')
    if chrome_bin_path:
        options.binary_location = chrome_bin_path
    return service, options


# driver = None
#
# def init():
#     global driver
#     driver = webdriver.Chrome(service=service, options=options)
#
#
#
# def de_init():
#     global
#     driver


def vimeo_video_checker(driver):
    for iframe in driver.find_elements(By.TAG_NAME, 'iframe'):
        iframe_src = iframe.get_attribute('src')
        if iframe_src.startswith('https://player.vimeo.com'):
            print(iframe_src)
            return True

    return False


prev_download_percent = ''


def video_download_process_checker(driver):
    global prev_download_percent

    media_shadow_root = driver.find_element(By.TAG_NAME, 'com-media').shadow_root
    percent = media_shadow_root.find_element(By.CSS_SELECTOR, 'com-media-downloading').shadow_root.find_element(
        By.CSS_SELECTOR, '#span_percent').text
    print(f'Video downloaded {percent}')
    finished = False
    if percent == '100%':
        finished = True
    elif prev_download_percent and (not percent):
        # There is a situation that when finished, the percent text is empty. So if previously it's > 0%(or empty),
        # and now it becomes empty, it's finished
        finished = True

    prev_download_percent = '' if finished else percent
    return finished


def download_dir_not_empty_checker():
    files = listdir(default_download_dir)
    return len(files) > 0 and splitext(files[0])[1].lower() == '.mp4'


def wait_until(driver, checker, timeout=20, interval=2):
    seconds_waited = 0
    while True:
        if checker(driver):
            return

        sleep(interval)
        seconds_waited += interval
        if seconds_waited > timeout:
            # TODO Should raise a timeout error
            print('Timeout to wait for video play')
            return


def wait_until_video_present(driver, timeout=60 * 5, interval=2):
    wait_until(driver, vimeo_video_checker, timeout, interval)


def wait_until_video_downloaded(driver, timeout=60 * 60, interval=5):
    wait_until(driver, video_download_process_checker, timeout, interval)


def wait_util_video_downloaded_by_file_existence(driver, timeout=60 * 60, interval=5):
    wait_until(driver, download_dir_not_empty_checker, timeout, interval)


# return: lesson_name, subs
def get_subs(page_content):
    soup = BeautifulSoup(page_content, 'html.parser')

    # find the title
    # title_container = soup.find('div', {'class': 'row module-title'})
    # title = title_container.find('h2').text
    title_container = soup.find('div', {'class': 'row title-row'})
    title = title_container.find('h1').text
    subs = []

    # find the subs(timeline and content)
    subs_table = soup.find('table')
    for tr in subs_table.find_all('tr'):
        tds = tr.find_all('td')
        timeline = tds[0].text
        sub = tds[1].find('span').text
        subs.append((timeline, sub))

    return guard_file_name(title), subs


def generate_subs_content(subs):
    subs_content_list = []
    for sub_item in subs:
        timeline, sub_content = sub_item
        subs_content_list.append(timeline)
        subs_content_list.append(sub_content)
        subs_content_list.append('')

    return '\n'.join(subs_content_list)


def download_lesson(driver, lesson_dir, lesson_url, lesson_name, explicit_play=False):
    if lesson_name.lower().startswith('request certificate'):
        print(f'>>>> {lesson_dir} {lesson_name}')
        print(f'Use cache file {cert_file_path}')
        shutil.copy(f'{cert_file_path}.mp4', lesson_dir)
        shutil.copy(f'{cert_file_path}.sub', lesson_dir)
        return True, True, f'{cert_file_path}.mp4'

    if lesson_name.lower().startswith('course resources'):
        print(f'>>>> {lesson_dir} {lesson_name}')
        print(f'Use cache file {res_file_path}')
        shutil.copy(f'{res_file_path}.mp4', lesson_dir)
        shutil.copy(f'{res_file_path}.sub', lesson_dir)
        return True, True, f'{res_file_path}.mp4'

    subs_downloaded = False
    video_downloaded = False

    driver.get(lesson_url)
    sleep(3)
    _, subs = get_subs(driver.page_source)
    lesson_name = guard_file_name(lesson_name)
    subs_file_path = f'{lesson_dir}/{lesson_name}.sub'
    with open(subs_file_path, 'w', encoding='utf-8') as f:
        # Make sure the unexpected chars are handled
        subs_str = generate_subs_content(subs)
        subs_str_safe = subs_str.encode('utf-8', 'replace').decode('utf-8', 'replace')
        f.write(subs_str_safe)
        subs_downloaded = True

    if explicit_play:
        play_arrow = driver.find_element(By.CLASS_NAME, 'play-arrow')
        play_arrow.click()

    wait_until_video_present(driver)

    extension_id = 'lmjnegcaeklhafolokijcfjliaokphfk'
    popup_url = f'chrome-extension://{extension_id}/content/sidebar.html'
    sleep(5)  # sleep some time to make sure we're safe to click the download button
    driver.get(popup_url)

    try:
        media_shadow_root = driver.find_element(By.TAG_NAME, 'com-media').shadow_root
        download_button = media_shadow_root.find_element(By.CSS_SELECTOR, '#vbox_right').find_element(By.CSS_SELECTOR,
                                                                                                      'com-media-discovered').shadow_root.find_element(
            By.CSS_SELECTOR, '#action_download')

        if download_button:
            download_button.click()
            # wait until downloaded:
            # TODO We should read the video length to setup the timeout
            # wait_util_video_downloaded_by_file_existence(500, 5)
            # We now replace the function above with a block of code(should be improved):
            waited = 0
            while True:
                files = listdir(default_download_dir)
                if len(files) > 0 and splitext(files[0])[1].lower() == '.mp4':
                    break
                sleep(5)
                waited += 5
                if waited >= 1000:
                    print(f'Download {lesson_name} timeout, skip')
                    break
            #
            # def download_dir_not_empty_checker():
            #     files = listdir(default_download_dir)
            #     return len(files) > 0 and splitext(files[0])[1].lower() == '.mp4'
    except NoSuchElementException as e:
        print("Failed to locate download button")
    except ElementNotInteractableException:
        print("Button not clickable")
    finally:
        print("Finish downloading")

    # Move the downloaded video file to the target folder
    # TODO This is done by moving the chrome download folder's file to the target folder.
    #  Should be improved.
    target_file_path = ''
    for file_path in glob(f'{download_dir}/*'):
        # Should be only ONE file. Make sure the default download dir is empty before downloading.
        _, file_ext = splitext(file_path)  # file_ext starts with '.'
        target_file_path = f'{lesson_dir}/{lesson_name}{file_ext}'

        shutil.move(file_path, target_file_path)
        video_downloaded = True
        break

    # TODO Should we quit driver?
    # driver.quit()
    return subs_downloaded, video_downloaded, target_file_path


def clean_download_dir():
    for file in os.listdir(default_download_dir):
        os.remove(file)
