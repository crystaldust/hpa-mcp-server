import json
from time import sleep

import requests
from bs4 import BeautifulSoup
from mcp.server import FastMCP
from selenium import webdriver

from utils.web import gen_driver_config

mcp = FastMCP('hpa')
service, options = gen_driver_config()

driver = webdriver.Chrome(service=service, options=options)

HPA_HOME_URL = 'https://hpacademy.com'
series_info = []


def get_series_courses_info(series_page_content):
    courses_info = []
    series_soup = BeautifulSoup(series_page_content, 'html.parser')
    course_title_h3s = series_soup.find_all('h3', {'class': 'courseSeries__preview__title equal'})
    for course_title_h3 in course_title_h3s:
        course_name = course_title_h3.text.strip()
        price = course_title_h3.find_previous_sibling('div', {'class': 'courseSeries__preview__price'}).text.strip()
        bottom_info = course_title_h3.find_next('div', {'class': 'courseSeries__preview__bottom'})
        course_duration = bottom_info.find('h5', {'class': 'courseSeries__preview__time'}).text.strip()
        num_lessons_str = bottom_info.find('h5', {'class': 'courseSeries__preview__lessons'}).text.strip()
        num_lessons = int(num_lessons_str.split()[0])

        goto_button = bottom_info.find('a')
        course_href = goto_button.attrs['href']
        course_url = f'{HPA_HOME_URL}{course_href}'

        courses_info.append({
            'name': course_name,
            'url': course_url,
            'price': price,
            'duration': course_duration,
            'num_lessons_str': num_lessons_str,
            'num_lessons': num_lessons,
        })

    return courses_info


@mcp.tool()
def get_hpa_course_info():
    """
    Get HPA(High Performance Academy) course info by visiting https://hpacademy.com, including course URL, number of lessons,
    total duration, price, etc.
    Some prerequisites:
    - The chrome driver path should be correctly specified by environment variable CHROME_DRIVER_PATH
    - Chrome user data directory and profile directory should be specified, and the profile should contain a logged-in HPA account.
    :return: HPA course info in json format.
    """
    with requests.get(HPA_HOME_URL) as res:
        soup = BeautifulSoup(res.text, 'html.parser')
        main_header = soup.find('div', {'class': 'main-header'})
        course_series_list = main_header.find('div', {'class': 'cre-dropdown'}).find_all('li')
        for course_series_li in course_series_list:
            series_a = course_series_li.find('a')
            series_href = series_a.attrs['href']
            # if series_href != '/courses/learn-how-to-build-engines/':
            #     continue
            series_name = series_a.text.strip()

            series_url = f'{HPA_HOME_URL}{series_href}'
            series_info_item = {
                'name': series_name,
                'url': series_url,
            }

            # Visit the pages by finding the 'GO TO COURSE' buttons
            driver.get(series_url)
            sleep(0.5)  # Essential, or the content might not be the same as finally shown on the page
            series_courses_info = get_series_courses_info(driver.page_source)
            series_info_item['courses'] = series_courses_info

            series_info.append(series_info_item)

    with open('./course_series_info.json', 'w') as f:
        f.write(json.dumps(series_info, indent=2))

    driver.quit()
    return json.dumps(series_info, indent=2)


if __name__ == '__main__':
    # The downside of stdio is, when migrating an existing project into MCP server, the original
    # debugging info by print or logger might affect the interaction between MCP Host and MCP Server.
    mcp.run(transport='stdio')
