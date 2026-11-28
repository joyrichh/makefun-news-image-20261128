import json
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


BASE_DIRECTORY = Path(__file__).resolve().parent
FONT_DIRECTORY = Path('/usr/share/fonts/truetype/dejavu')
WIDTH = HEIGHT = 1024
SCALE = 2
MEASUREMENTS = []
BLOCKS = []
PALETTE = {
    'navy': '#102A43', 'deep': '#0B1F33', 'gold': '#F2C14E',
    'paper': '#FAFBFC', 'white': '#FFFFFF', 'ink': '#102A43',
    'muted': '#41576B', 'rule': '#CBD8E2', 'ocean': '#EDF4F8',
    'land': '#CAD9E3', 'coast': '#9CB3C3', 'pin': '#B9470B',
}
FONTS = {'regular': 'DejaVuSans.ttf', 'bold': 'DejaVuSans-Bold.ttf', 'serif': 'DejaVuSerif-Bold.ttf'}
SECTION_BOUNDS = {
    'masthead': (0, 0, 1024, 90),
    'featured': (0, 90, 1024, 380),
    'map': (0, 380, 1024, 520),
    'timeline': (0, 520, 1024, 597),
    'list': (0, 597, 1024, 903),
    'date_check': (0, 903, 1024, 967),
    'footer': (0, 967, 1024, 1024),
}


@lru_cache(maxsize=None)
def font(face, size):
    return ImageFont.truetype(str(FONT_DIRECTORY / FONTS[face]), round(size * SCALE))


def contains(outer, inner):
    return outer[0] <= inner[0] <= inner[2] <= outer[2] and outer[1] <= inner[1] <= inner[3] <= outer[3]


def scaled(points):
    return tuple(round(value * SCALE) for value in points)


class NewsPage:
    def __init__(self):
        self.image = Image.new('RGB', (WIDTH * SCALE, HEIGHT * SCALE), PALETTE['paper'])
        self.draw = ImageDraw.Draw(self.image)
        self.section = 'masthead'

    def rectangle(self, bounds, fill, outline=None, width=1, radius=0):
        if radius:
            self.draw.rounded_rectangle(scaled(bounds), radius=round(radius * SCALE), fill=fill, outline=outline, width=round(width * SCALE))
        else:
            self.draw.rectangle(scaled(bounds), fill=fill, outline=outline, width=round(width * SCALE))

    def ellipse(self, bounds, fill=None, outline=None, width=1):
        self.draw.ellipse(scaled(bounds), fill=fill, outline=outline, width=max(1, round(width * SCALE)))

    def stroke(self, points, fill, width=1):
        self.draw.line([scaled(point) for point in points], fill=fill, width=max(1, round(width * SCALE)), joint='curve')

    def polygon(self, points, fill, outline=None):
        self.draw.polygon([scaled(point) for point in points], fill=fill)
        if outline:
            self.stroke([*points, points[0]], outline, 0.6)

    def width(self, text, chosen_font):
        return self.draw.textlength(text, font=chosen_font) / SCALE

    def wrap(self, text, chosen_font, width):
        lines = []
        current = []
        for word in text.split(' '):
            candidate = ' '.join([*current, word])
            if current and self.width(candidate, chosen_font) > width - 1:
                lines.append(' '.join(current))
                current = [word]
            else:
                current.append(word)
        lines.append(' '.join(current))
        assert ' '.join(lines) == text, ('text altered', text, lines)
        return lines

    def text(self, text, position, chosen_font, color, bounds, label, align='left'):
        assert text and '\n' not in text
        assert contains(SECTION_BOUNDS[self.section], bounds), (label, 'section', self.section, bounds)
        advance = self.width(text, chosen_font)
        assert advance <= bounds[2] - bounds[0], (label, 'advance', advance, bounds)
        left, top = position
        if align == 'center':
            left -= advance / 2
        elif align == 'right':
            left -= advance
        location = scaled((left, top))
        rectangle = self.draw.textbbox(location, text, font=chosen_font, anchor='lt')
        if rectangle[0] < bounds[0] * SCALE:
            left += (bounds[0] * SCALE - rectangle[0]) / SCALE
        if rectangle[2] > bounds[2] * SCALE:
            left -= (rectangle[2] - bounds[2] * SCALE) / SCALE
        location = scaled((left, top))
        rectangle = tuple(value / SCALE for value in self.draw.textbbox(location, text, font=chosen_font, anchor='lt'))
        assert contains(bounds, rectangle), (label, rectangle, bounds)
        MEASUREMENTS.append({'label': label, 'text': text, 'bbox': rectangle, 'bounds': bounds, 'section': self.section, 'font_size': chosen_font.size / SCALE, 'advance': advance})
        self.draw.text(location, text, font=chosen_font, fill=color, anchor='lt')
        return rectangle

    def block(self, text, bounds, face, maximum, minimum, limit, color, label, leading=None):
        for half_size in range(round(maximum * 2), round(minimum * 2) - 1, -1):
            chosen_font = font(face, half_size / 2)
            lines = self.wrap(text, chosen_font, bounds[2] - bounds[0])
            line_step = leading or chosen_font.size / SCALE + 1.5
            heights = [self.draw.textbbox((0, 0), line, font=chosen_font, anchor='lt')[3] / SCALE for line in lines]
            if len(lines) <= limit and max(self.width(line, chosen_font) for line in lines) <= bounds[2] - bounds[0] - 1 and (len(lines) - 1) * line_step + heights[-1] <= bounds[3] - bounds[1]:
                break
        else:
            raise ValueError(f'Cannot fit complete {label}: {text}')
        previous_bottom = bounds[1]
        for index, line in enumerate(lines):
            rectangle = self.text(line, (bounds[0], bounds[1] + index * line_step), chosen_font, color, bounds, label)
            assert rectangle[1] >= previous_bottom, ('overlapping lines', label)
            previous_bottom = rectangle[3]
        BLOCKS.append({'label': label, 'text': text, 'lines': lines, 'font_size': chosen_font.size / SCALE, 'bounds': bounds, 'line_limit': limit})
        return lines

    def masthead(self):
        self.section = 'masthead'
        self.rectangle(SECTION_BOUNDS[self.section], PALETTE['navy'])
        self.text('WORLD NEWS • SATURDAY', (18, 9), font('bold', 11), PALETTE['gold'], (16, 6, 1008, 23), 'masthead kicker')
        self.text('28 NOVEMBER 2026', (17, 27), font('serif', 36), PALETTE['white'], (16, 23, 840, 66), 'masthead date')
        self.text('41 DATED STORIES • 30+ REGIONS • MAP • UTC TIMELINE • DATE CHECK', (19, 70), font('bold', 10), '#DBE7EF', (16, 67, 1008, 83), 'masthead subline')
        self.rectangle((862, 13, 1007, 59), PALETTE['gold'], radius=3)
        self.text('SATURDAY', (934, 20), font('bold', 11), PALETTE['navy'], (865, 16, 1004, 33), 'date badge day', 'center')
        self.text('28 NOV', (934, 36), font('bold', 17), PALETTE['navy'], (865, 33, 1004, 57), 'date badge date', 'center')
        self.stroke([(16, 87), (1008, 87)], PALETTE['gold'], 3)

    def scene(self, number, left, top, color):
        self.rectangle((left, top, left + 31, top + 27), '#F1F6F9', '#DDE6ED', 0.6, 4)
        if number == 1:
            self.stroke([(left + 4, top + 14), (left + 27, top + 14)], color, 2)
            self.stroke([(left + 16, top + 6), (left + 16, top + 22)], color, 2)
            self.polygon([(left + 9, top + 14), (left + 16, top + 9), (left + 23, top + 14), (left + 16, top + 19)], color)
            for rotor_x in (5, 26):
                self.ellipse((left + rotor_x - 3, top + 10, left + rotor_x + 3, top + 17), None, color, 0.8)
        elif number in (2, 5):
            self.rectangle((left + 5, top + 12, left + 26, top + 23), color, radius=1)
            self.polygon([(left + 5, top + 12), (left + 10, top + 8), (left + 23, top + 8), (left + 26, top + 12)], color)
            self.rectangle((left + 12, top + 2, left + 22, top + 13), '#FFFFFF', color, 0.8)
            self.stroke([(left + 14, top + 7), (left + 17, top + 9), (left + 21, top + 5)], color, 1.5)
            self.stroke([(left + 11, top + 14), (left + 23, top + 14)], '#FFFFFF', 1)
        elif number == 3:
            for water_y in (22, 25):
                self.stroke([(left + 3, top + water_y), (left + 12, top + water_y - 1), (left + 19, top + water_y + 1), (left + 29, top + water_y)], '#74AFCC', 0.8)
            self.polygon([(left + 3, top + 14), (left + 28, top + 14), (left + 23, top + 21), (left + 9, top + 21)], color)
            self.rectangle((left + 11, top + 7, left + 21, top + 14), color)
            self.stroke([(left + 8, top + 3), (left + 8, top + 15)], color, 1)
        elif number == 4:
            self.rectangle((left + 4, top + 11, left + 16, top + 23), '#7891A6')
            self.polygon([(left + 2, top + 11), (left + 10, top + 5), (left + 18, top + 11)], '#536F86')
            self.rectangle((left + 8, top + 16, left + 12, top + 23), '#FFFFFF')
            self.polygon([(left + 22, top + 3), (left + 24, top + 9), (left + 29, top + 7), (left + 27, top + 13), (left + 30, top + 18), (left + 24, top + 16), (left + 21, top + 22), (left + 19, top + 15), (left + 15, top + 12), (left + 20, top + 9)], color)
            self.ellipse((left + 21, top + 10, left + 25, top + 14), '#FFD399')
        else:
            for index, height in enumerate((5, 9, 7, 15)):
                self.rectangle((left + 6 + index * 5, top + 23 - height, left + 9 + index * 5, top + 23), '#91D2E0')
            self.stroke([(left + 4, top + 18), (left + 12, top + 12), (left + 18, top + 15), (left + 27, top + 4)], color, 2)
            self.polygon([(left + 22, top + 5), (left + 28, top + 3), (left + 27, top + 10)], color)

    def featured(self, stories):
        self.section = 'featured'
        captions = ['DRONES / RUSSIAN CLAIM', 'NUCLEAR YES VOTES', 'SHIP-DISABLING ACTION', 'ABOUT 110 WOUNDED', 'LABOR RULE ENDS', 'DOW CLOSE / FRIDAY']
        for index, story in enumerate(stories):
            left = 16 + index % 3 * 333
            top = 98 + index // 3 * 140
            card = (left, top, left + 325, top + 136)
            color = story['color']
            self.rectangle(card, PALETTE['white'], '#CAD8E3', 0.7, 7)
            self.rectangle((left, top + 8, left + 4, top + 128), color, radius=1)
            tag_text = f"{story['n']:02d}  {story['tag']}"
            tag_width = self.width(tag_text, font('bold', 8)) + 12
            self.rectangle((left + 10, top + 9, left + 10 + tag_width, top + 25), color, radius=4)
            self.text(tag_text, (left + 16, top + 13), font('bold', 8), '#FFFFFF', (left + 13, top + 10, left + 13 + tag_width, top + 24), f"story {story['n']} tag")
            self.scene(story['n'], left + 135, top + 7, color)
            self.block(story['bignumber'], (left + 178, top + 4, left + 314, top + 33), 'serif', 27, 22, 1, color, f"story {story['n']} big number")
            self.block(captions[index], (left + 178, top + 33, left + 315, top + 42), 'bold', 7, 6.5, 1, PALETTE['muted'], f"story {story['n']} number meaning")
            self.block(story['headline'], (left + 10, top + 46, left + 315, top + 79), 'bold', 15, 12.5, 2, PALETTE['ink'], f"story {story['n']} headline")
            self.block(story['summary'], (left + 10, top + 84, left + 315, top + 119), 'regular', 10.5, 10.5, 3, PALETTE['muted'], f"story {story['n']} summary", 11.5)
            self.block(f"{story['source']} · {story['confidence']}", (left + 10, top + 124, left + 315, top + 134), 'bold', 8, 7.5, 1, color, f"story {story['n']} source and confidence")

    def project(self, longitude, latitude):
        return (18 + (longitude + 180) / 360 * 988, 400 + (85 - latitude) / 145 * 99)

    def map_strip(self, pins):
        self.section = 'map'
        self.rectangle(SECTION_BOUNDS[self.section], PALETTE['ocean'])
        self.text('WORLD MAP / 12 PIN LOCATIONS', (18, 384), font('bold', 9), PALETTE['navy'], (16, 382, 1008, 398), 'map heading')
        self.text('PIN N = STORY N', (1005, 385), font('regular', 7), PALETTE['muted'], (650, 382, 1008, 397), 'map key explanation', 'right')
        for longitude in range(-150, 181, 30):
            self.stroke([self.project(longitude, 85), self.project(longitude, -60)], '#DCE7EE', 0.5)
        for latitude in (-45, -15, 15, 45, 75):
            self.stroke([self.project(-180, latitude), self.project(180, latitude)], '#DCE7EE', 0.5)
        continents = [
            [(-168, 66), (-152, 71), (-141, 69), (-130, 62), (-123, 55), (-110, 58), (-100, 65), (-83, 70), (-63, 60), (-54, 51), (-66, 45), (-76, 34), (-82, 25), (-90, 20), (-97, 16), (-107, 23), (-114, 31), (-123, 41), (-133, 53), (-154, 58)],
            [(-73, 60), (-47, 59), (-23, 73), (-37, 83), (-57, 81)],
            [(-81, 12), (-70, 10), (-61, 8), (-50, 2), (-36, -7), (-40, -21), (-49, -29), (-56, -36), (-67, -55), (-74, -46), (-73, -29), (-79, -8)],
            [(-11, 36), (-10, 44), (-4, 49), (6, 54), (10, 62), (25, 71), (44, 68), (54, 57), (43, 48), (35, 42), (24, 37), (14, 42), (9, 38), (1, 36)],
            [(-17, 35), (-2, 37), (12, 33), (25, 32), (34, 30), (44, 12), (51, 10), (43, -10), (36, -21), (25, -35), (16, -28), (11, -7), (1, 4), (-12, 7), (-17, 20)],
            [(31, 42), (45, 60), (64, 70), (96, 76), (125, 71), (156, 62), (179, 61), (165, 49), (146, 46), (134, 33), (121, 23), (111, 17), (107, 5), (99, 8), (93, 21), (85, 23), (79, 8), (70, 22), (59, 26), (49, 13), (43, 15), (35, 31)],
            [(113, -21), (124, -14), (136, -12), (144, -17), (153, -26), (150, -38), (137, -39), (128, -33), (115, -34)],
            [(47, -13), (51, -16), (49, -25), (45, -24)],
            [(130, 32), (141, 44), (145, 43), (137, 34)],
            [(-8, 50), (-7, 59), (-2, 58), (1, 52)],
            [(96, 5), (106, -6), (118, -7), (123, -3), (115, 4), (107, 0)],
            [(168, -35), (176, -38), (169, -47), (165, -44)],
        ]
        for shape in continents:
            self.polygon([self.project(*point) for point in shape], PALETTE['land'], PALETTE['coast'])
        relief = [(-133, 56, -114, 34), (-110, 61, -97, 38), (-76, 5, -69, -41), (22, 3, 32, -20), (3, 27, 24, 26), (44, 45, 88, 45), (71, 35, 98, 33), (103, 53, 128, 51), (130, -23, 146, -27)]
        for start_lon, start_lat, end_lon, end_lat in relief:
            start_x, start_y = self.project(start_lon, start_lat)
            end_x, end_y = self.project(end_lon, end_lat)
            for offset in range(-2, 3):
                self.stroke([(start_x, start_y + offset * 1.5), ((start_x + end_x) / 2, (start_y + end_y) / 2 - 1 + offset), (end_x, end_y + offset)], '#B9CDD9', 0.5)
        offsets = {4: (13, -12), 1: (13, -10), 3: (20, 3), 2: (15, -2), 5: (12, 4), 10: (-18, -12), 9: (13, 17), 14: (-14, -3), 11: (-1, -3), 12: (-18, 22), 13: (4, 24), 16: (-18, 14)}
        centers = []
        for pin in pins:
            target_x, target_y = self.project(pin['longitude'], pin['latitude'])
            offset_x, offset_y = offsets[pin['n']]
            center_x, center_y = target_x + offset_x, target_y + offset_y
            assert all((center_x - other_x) ** 2 + (center_y - other_y) ** 2 >= 17 ** 2 for other_x, other_y in centers), ('overlapping map pins', pin['n'])
            centers.append((center_x, center_y))
            self.stroke([(target_x, target_y), (center_x, center_y)], PALETTE['pin'], 0.7)
            self.ellipse((target_x - 1.5, target_y - 1.5, target_x + 1.5, target_y + 1.5), PALETTE['pin'])
            self.ellipse((center_x - 8, center_y - 8, center_x + 8, center_y + 8), PALETTE['pin'], '#FFFFFF', 0.8)
            self.text(str(pin['n']), (center_x, center_y - 3), font('bold', 8), '#FFFFFF', (center_x - 7, center_y - 6, center_x + 7, center_y + 7), f"map pin {pin['n']}", 'center')
        legend = 'PIN N = STORY N · ' + ' · '.join(f"{pin['n']} {pin['location']}" for pin in pins)
        self.block(legend, (18, 507, 1006, 518), 'regular', 8, 7, 1, PALETTE['muted'], 'map legend')

    def timeline(self, events):
        self.section = 'timeline'
        self.rectangle(SECTION_BOUNDS[self.section], PALETTE['navy'])
        self.text('THE DAY IN UTC', (18, 525), font('bold', 10), PALETTE['gold'], (16, 522, 1008, 540), 'timeline heading')
        for index, event in enumerate(events):
            left = 18 + 124 * index
            if index:
                self.stroke([(left - 6, 545), (left - 6, 590)], '#3B5872', 0.6)
            self.text(event['time'], (left, 546), font('bold', 11), PALETTE['gold'], (left, 543, left + 116, 560), f'timeline {index + 1} time')
            for line_index, line in enumerate(event['event'].split('\n')):
                self.block(line, (left, 563 + 12 * line_index, left + 116, 575 + 12 * line_index), 'regular', 9.5, 8.5, 1, '#FFFFFF', f'timeline {index + 1} event {line_index + 1}')

    def story_list(self, stories):
        self.section = 'list'
        self.rectangle(SECTION_BOUNDS[self.section], PALETTE['paper'])
        self.text('THE FULL FRONT PAGE / STORIES 07–41', (18, 601), font('bold', 9), PALETTE['navy'], (16, 599, 1008, 612), 'list heading')
        columns = [stories[:12], stories[12:24], stories[24:]]
        for column_index, column in enumerate(columns):
            left = 16 + column_index * 333
            right = left + 325
            if column_index:
                self.stroke([(left - 4, 615), (left - 4, 901)], '#D8E2EA', 0.5)
            for row_index, story in enumerate(column):
                top = round((615 + row_index * 23.75) * SCALE) / SCALE
                self.text(f"{story['n']:02d}", (left, top + 1), font('bold', 10), story['color'], (left, top, left + 18, top + 12), f"list {story['n']} number")
                self.block(story['headline'], (left + 22, top, right, top + 10), 'bold', 9.5, 9.5, 1, PALETTE['ink'], f"story {story['n']} headline")
                self.block(story['summary'], (left + 22, top + 9, right, top + 16.2), 'regular', 7.5, 7.5, 1, PALETTE['muted'], f"story {story['n']} summary")
                primary = story['source'].split(' / ')[0]
                if primary == 'Adobe via CNBC TV18':
                    primary = 'Adobe / CNBC'
                byline = f"{primary} · {story['confidence']}"
                self.text(byline, (left + 22, top + 16.2), font('bold', 7), PALETTE['navy'], (left + 22, top + 16, right, top + 23.3), f"story {story['n']} source and confidence")
                self.stroke([(left + 22, top + 23.45), (right, top + 23.45)], '#D5E0E8', 0.4)

    def date_check(self, items):
        self.section = 'date_check'
        self.rectangle(SECTION_BOUNDS[self.section], '#FFF7E4')
        self.rectangle((16, 906, 1008, 965), '#FFF7E4', '#D5A430', 0.8, 4)
        self.text('DATE CHECK — EXCLUDED:', (24, 910), font('bold', 9), PALETTE['navy'], (22, 908, 1001, 922), 'date-check heading')
        for index, item in enumerate(items):
            left = 24 + index % 3 * 326
            top = 925 + index // 3 * 10
            self.block(f'{index + 1}. {item}', (left, top, left + 312, top + 10), 'regular', 8, 7.5, 1, PALETTE['muted'], f'excluded {index + 1}')
        note = 'First-reported rule: Friday-session US/China market moves + late-Friday Gaza clinic strike first reported Sat 28 Nov 2026.'
        self.block(note, (24, 956, 1000, 965), 'bold', 8, 7.5, 1, PALETTE['navy'], 'first-reported rule')

    def footer(self, news):
        self.section = 'footer'
        self.rectangle(SECTION_BOUNDS[self.section], PALETTE['deep'])
        self.stroke([(16, 968), (1008, 968)], PALETTE['gold'], 2)
        self.block(f"Sources: {' · '.join(news['sources'])} — 28 November 2026", (18, 978, 1006, 992), 'regular', 9, 8, 1, '#DCE7EF', 'footer sources')
        self.text('All 41 stories first reported 28 Nov 2026', (512, 1001), font('bold', 13), PALETTE['gold'], (16, 997, 1008, 1020), 'footer date', 'center')


def validate_news(news):
    assert (news['date'], news['day']) == ('2026-11-28', 'Saturday')
    assert [story['n'] for story in news['stories']] == list(range(1, 42))
    assert [story['n'] for story in news['stories'] if story['featured']] == list(range(1, 7))
    assert all(story['confidence'] in {'OFFICIAL', 'REPORTED', 'CONFIRMED', 'CLAIM'} for story in news['stories'])
    assert all(story['first_reported'] == '2026-11-28' for story in news['stories'])
    assert len(news['timeline']) == 8 and len(news['pins']) == 12 and len(news['excluded']) == 7
    assert [pin['n'] for pin in news['pins']] == [4, 1, 3, 2, 5, 10, 9, 14, 11, 12, 13, 16]
    assert len(set(news['regions'])) >= 30
    sections = list(SECTION_BOUNDS.values())
    assert sections[0][1] == 0 and sections[-1][3] == HEIGHT
    assert all(first[3] == second[1] for first, second in zip(sections, sections[1:]))


def build():
    news = json.loads((BASE_DIRECTORY / 'news.json').read_text(encoding='utf-8'))
    validate_news(news)
    MEASUREMENTS.clear()
    BLOCKS.clear()
    page = NewsPage()
    page.masthead()
    page.featured(news['stories'][:6])
    page.map_strip(news['pins'])
    page.timeline(news['timeline'])
    page.story_list(news['stories'][6:])
    page.date_check(news['excluded'])
    page.footer(news)
    rendered = page.image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    destination = BASE_DIRECTORY / 'entry.png'
    rendered.save(destination, format='PNG', optimize=True, compress_level=9)
    byte_size = destination.stat().st_size
    assert rendered.size == (1024, 1024)
    assert 250 * 1024 <= byte_size <= 1_048_576, byte_size
    assert all(' '.join(block['lines']) == block['text'] for block in BLOCKS)
    assert all(len(block['lines']) <= block['line_limit'] for block in BLOCKS)
    print(f'entry.png: 1024x1024 RGB; {byte_size:,} bytes; {len(MEASUREMENTS)} measured lines; {len(BLOCKS)} complete text blocks')
    print(f"41 stories; {len(news['regions'])} distinct named regions; 12 pins; 8 UTC events; 7 exclusions")
    for kind in ('headline', 'summary'):
        selected = [block['font_size'] for block in BLOCKS if block['label'].endswith(kind)]
        print(f'{kind} font range: {min(selected):g}–{max(selected):g}px')
    return destination


if __name__ == '__main__':
    build()
