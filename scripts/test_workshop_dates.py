import unittest
from workshop_dates import cfp_links, day_of, extract

EACL = {'date': '2027-03-09', 'end': '2027-03-14'}


def read(html, year=2027, meeting=EACL):
    return [(r['stage'], day_of(r)) for r in extract(html, 'https://example.org/', year, meeting)]


class WorkshopDates(unittest.TestCase):
    def test_list_table_and_separate_blocks(self):
        self.assertEqual(read('<ul><li>Submission deadline: December 28, 2026</li><li>Notification of acceptance: Jan 22nd, 2027</li><li>Workshop: 13 March 2027</li></ul>'),
                         [('paper', '2026-12-28'), ('notification', '2027-01-22'), ('conference', '2027-03-13')])
        self.assertEqual(read('<table><tr><td>Camera-ready deadline</td><td>January 27, 2027</td></tr></table>'), [('camera', '2027-01-27')])
        label_first = '<div>Submission deadline</div><div>December 28, 2026</div><div>Author notification</div><div>January 22, 2027</div>'
        date_first = '<div>December 28, 2026</div><div>Submission deadline</div><div>January 22, 2027</div><div>Author notification</div>'
        for html in (label_first, date_first): self.assertEqual(read(html), [('paper', '2026-12-28'), ('notification', '2027-01-22')])

    def test_extension_replaces_the_old_date(self):
        for line in ('Submission deadline: <del>December 23, 2026</del> December 28, 2026',
                     'Submission deadline: <span style="text-decoration: line-through">December 23, 2026</span> December <span>2</span><span>8</span>, 2026',
                     'Submission deadline: December 23, 2026 Extended: December 28, 2026',
                     'December 28, 2026: Papers due (extended from December 23, 2026)'):
            self.assertEqual(read(f'<p>{line}</p>'), [('paper', '2026-12-28')], line)

    def test_fully_struck_line_is_a_completed_milestone(self):
        self.assertEqual(read('<li><s>Submission deadline: December 1, 2026</s></li>'), [('paper', '2026-12-01')])

    def test_last_editions_page_yields_nothing(self):
        self.assertEqual(read('<li>Submission deadline: January 5, 2026</li><li>Workshop: March 28, 2026</li>'), [])
        self.assertEqual(read('<li>Submission deadline: December 20, 2026</li><li>Workshop: March 28, 2026</li>'), [])

    def test_dates_without_a_year_are_not_guessed(self):
        self.assertEqual(read('<li>Submission deadline: December 28</li>'), [])
        self.assertEqual(read('<title>A workshop, 2026 and 2027</title><li>Submission deadline: December 28</li>'), [])

    def test_a_page_naming_its_edition_supplies_the_year(self):
        page = '<title>AfricaNLP 2027</title><li>Submission deadline: {}</li>'
        self.assertEqual(read(page.format('December 28')), [('paper', '2026-12-28')])
        self.assertEqual(read(page.format('Monday, December 28')), [('paper', '2026-12-28')])
        self.assertEqual(read(page.format('Friday, December 28')), [], 'the weekday belongs to another year')
        self.assertEqual(read(page.format('December 28'), meeting=None), [])

    def test_weekday_in_brackets(self):
        self.assertEqual(read('<tr><td>Direct paper submission due</td><td>January 7 (Thu), 2027</td></tr>'), [('paper', '2027-01-07')])

    def test_uncollected_first_step_does_not_shift_the_list(self):
        steps = lambda *x: ''.join(f'<div>{t}</div>' for t in x)
        self.assertEqual(read(steps('Submissions open', 'October 12, 2026', 'Submission deadline', 'November 20, 2026', 'Final notification', 'December 1, 2026', 'Contact')),
                         [('paper', '2026-11-20'), ('notification', '2026-12-01')])
        self.assertEqual(read(steps('Important dates', 'October 12, 2026', 'Submissions open', 'November 20, 2026', 'Submission deadline', 'December 1, 2026', 'Final notification')),
                         [('paper', '2026-11-20'), ('notification', '2026-12-01')])
        self.assertEqual(read(steps('Submission deadline', 'November 20, 2026', 'Final notification')), [], 'either label could own the date')

    def test_the_meeting_settles_a_list_with_labels_at_both_ends(self):
        html = ''.join(f'<div>{t}</div>' for t in ('Submission deadline', 'December 20, 2026', 'Notification', 'January 20, 2027', 'Workshop', 'March 13, 2027', 'Submission guidelines'))
        self.assertEqual(read(html), [('paper', '2026-12-20'), ('notification', '2027-01-20'), ('conference', '2027-03-13')])

    def test_an_unset_workshop_day_does_not_take_the_previous_date(self):
        html = ''.join(f'<div>{t}</div>' for t in ('Submissions open', 'October 12, 2026', 'Submission deadline', 'December 20, 2026', 'Final notification', 'January 20, 2027', 'Workshop day', 'To be announced'))
        self.assertEqual(read(html), [('paper', '2026-12-20'), ('notification', '2027-01-20')])

    def test_section_title_after_a_list_is_not_a_label(self):
        html = ''.join(f'<div>{t}</div>' for t in ('Paper submission', 'December 20, 2026', 'Author notification', 'January 20, 2027', 'Submission Details'))
        self.assertEqual(read(html), [('paper', '2026-12-20'), ('notification', '2027-01-20')])

    def test_news_about_an_extension_does_not_date_the_deadline(self):
        self.assertEqual(read('<p>December 12, 2026</p><p>Direct submission deadline extended to December 20</p>'), [])

    def test_former_deadline_is_not_shown(self):
        self.assertEqual(read('<p>Submission deadline (extended) Extended from December 20, 2026</p>'), [])
        self.assertEqual(read('<p>Submission deadline: December 20, 2026 Original deadline</p>'), [])

    def test_reason_for_a_missing_deadline(self):
        notes = set(); extract('<li>Submission deadline: December 20, 2026</li><li>Submission deadline: December 28, 2026</li>', 'https://example.org/', 2027, EACL, notes)
        self.assertIn('conflict', notes)

    def test_other_deadlines_are_not_paper_deadlines(self):
        for label in ('Challenge submission deadline', 'Shared task paper deadline', 'Early registration deadline', 'Workshop proposal submission deadline', 'Submissions open', 'Reviews due', 'System submission deadline'):
            self.assertEqual(read(f'<li>{label}: December 28, 2026</li>'), [], label)
        self.assertEqual(read('<li>Submission deadline: December 28, 2026 Submissions open</li>'), [])

    def test_unnamed_deadline_needs_a_submission_context(self):
        self.assertEqual(read('<p>Send the final PDF.</p><p>Deadline: January 22, 2027</p>'), [])
        self.assertEqual(read('<h2>Important Dates</h2><p>Submissions open: October 1, 2026</p><p>Deadline: January 15, 2027</p>'), [('paper', '2027-01-15')])

    def test_news_does_not_become_a_notification(self):
        self.assertEqual(read('<p>January 22, 2027: Accepted papers list is now available!</p>'), [])

    def test_uncertain_workshop_day_is_left_out(self):
        self.assertEqual(read('<li>Workshop: in the week 9-14 March 2027 (TBD)</li>'), [])

    def test_contradicting_dates_are_left_out(self):
        self.assertEqual(read('<li>Submission deadline: December 20, 2026</li><li>Submission deadline: December 28, 2026</li>'), [])
        self.assertEqual(read('<li>Submission deadline: January 28, 2027</li><li>Notification: January 20, 2027</li>'), [])

    def test_tracks_are_kept_apart(self):
        rows = extract('<li>Direct submission deadline (archival): December 19, 2026</li><li>Non-archival paper submission deadline: January 13, 2027</li>', 'https://example.org/', 2027, EACL)
        self.assertEqual([r['label'] for r in rows], ['Direct submission deadline (archival)', 'Non-archival paper submission deadline'])

    def test_clock_and_zone_come_only_from_the_page(self):
        value = lambda line, extra='': extract(f'<li>{line}</li>{extra}', 'https://example.org/', 2027, EACL)[0]
        self.assertEqual(value('Submission deadline: December 28, 2026, 11:59:59 PM AoE')['at'], '2026-12-28T23:59:00-12:00')
        self.assertNotIn('at', value('Submission deadline: December 28, 2026'))
        self.assertEqual(value('Submission deadline: December 28, 2026', '<p>All deadlines are 11:59 PM AoE.</p>')['at'], '2026-12-28T23:59:00-12:00')
        self.assertNotIn('at', value('Notification: January 22, 2027 (AoE)'))

    def test_only_the_workshops_own_pages_are_followed(self):
        html = '<a href="/cfp">Call for Papers</a><a href="https://other.org/cfp">Call for Papers</a><a href="/2024/cfp">CFP 2024</a><a href="/accepted">Accepted papers</a><a href="/cfp.pdf">CFP</a>'
        self.assertEqual(cfp_links(html, 'https://example.org/'), ['https://example.org/cfp'])
        self.assertEqual(cfp_links('<a href="/view/b/cfp">Call for Papers</a><a href="/view/a/cfp">Call for Papers</a>', 'https://sites.google.com/view/a/home'), ['https://sites.google.com/view/a/cfp'])


if __name__ == '__main__': unittest.main()
