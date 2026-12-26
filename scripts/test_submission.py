import unittest

from submission import collect, combine, find, items, portal


def limits(*lines): return {r['type']: (r.get('min'), r['max'], r.get('refs')) for r in items(lines)}


class PortalTests(unittest.TestCase):
    def test_current_edition(self):
        hit = portal('https://openreview.net/group?id=eacl.org/EACL/2027/Workshop/CHOMPS&referrer=%5BHomepage%5D(%2F)#tab-your-consoles', 'Direct submission', 'EACL', 2027)
        self.assertEqual((hit['system'], hit['kind'], hit['url']), ('OpenReview', 'submit', 'https://openreview.net/group?id=eacl.org/EACL/2027/Workshop/CHOMPS'))

    def test_last_years_portal_is_rejected(self):
        for url in ('https://openreview.net/group?id=AAAI.org/2026/Workshop/AICS', 'https://softconf.com/acl2025/slavicnlp2025/', 'https://openreview.net/group?id=AAAI.org%2F2026%2FWorkshop%2FNeuroAI',
                    'https://easychair.org/conferences/?conf=aaai26clip'):
            self.assertIsNone(portal(url, 'Submission', 'AAAI', 2027), url)

    def test_another_venue_is_rejected(self): self.assertIsNone(portal('https://openreview.net/group?id=EMNLP/2027/Workshop/ORACLE', 'OpenReview', 'EACL', 2027))

    def test_papers_profiles_and_help_are_not_portals(self):
        for url in ('https://openreview.net/pdf?id=RwMpaWsJUc', 'https://openreview.net/forum?id=f5VBPtrfl5', 'https://openreview.net/profile?id=~A_B1', 'https://cmt3.research.microsoft.com/docs/help/general/account-creation.html', 'https://easychair.org/'):
            self.assertIsNone(portal(url, 'Submit', 'AAAI', 2027), url)

    def test_forms_only_when_they_take_submissions(self):
        self.assertIsNotNone(portal('https://forms.gle/abc', 'Submit via Google Forms', 'AAAI', 2027))
        for text in ('Apply to Review', 'Reviewer sign-up: submit here', 'this form', 'Submit feedback'): self.assertIsNone(portal('https://forms.gle/abc', text, 'AAAI', 2027), text)

    def test_only_known_systems_over_the_web(self):
        for url in ('https://openreview.net.evil.example/group?id=AAAI.org/2027/Workshop/X', 'javascript:alert(1)', 'https://user@openreview.net/group?id=AAAI.org/2027/X', 'https://example.org/submit'):
            self.assertIsNone(portal(url, 'Submit', 'AAAI', 2027), url)

    def test_google_redirect_and_commitment(self):
        hit = portal('https://www.google.com/url?q=https%3A%2F%2Fopenreview.net%2Fgroup%3Fid%3Deacl.org%2FEACL%2F2027%2FWorkshop%2FMultiDems_ARR_Commitment&sa=D', 'ARR Submission', 'EACL', 2027)
        self.assertEqual((hit['kind'], hit['url'][-24:]), ('commit', 'MultiDems_ARR_Commitment'))


class ItemTests(unittest.TestCase):
    def test_each_kind_gets_its_own_limit(self):
        self.assertEqual(limits('We invite full papers of up to 8 pages and short papers of up to 4 pages, excluding references.'), {'full': (None, 8, 'excluded'), 'short': (None, 4, 'excluded')})
        self.assertEqual(limits('We solicit 2-4 page position papers and 6-8 page regular papers in AAAI format.'), {'position': (2, 4, None), 'regular': (6, 8, None)})
        self.assertEqual(limits('The paper should not exceed 6 pages (regular papers) or 10 pages (long papers).'), {'regular': (None, 6, None), 'full': (None, 10, None)})
        self.assertEqual(limits('Full papers · up to 8 pages Short papers · up to 4 pages Demo papers · up to 4 pages'), {'full': (None, 8, None), 'short': (None, 4, None), 'demo': (None, 4, None)})
        self.assertEqual(limits('Archival submission may consist of up to 8 pages (long) or 4 pages (short) of content.'), {'full': (None, 8, None), 'short': (None, 4, None)})
        self.assertEqual(limits('either long (8 pages) or short (4 pages)'), {'full': (None, 8, None), 'short': (None, 4, None)})

    def test_written_numbers(self): self.assertEqual(limits('Long papers of up to eight (8) pages.'), {'full': (None, 8, None)})

    def test_a_line_title_names_the_kind(self):
        self.assertEqual(limits('Short papers : Research/position papers of up to 4 pages (excluding references).'), {'short': (None, 4, 'excluded')})
        self.assertEqual(limits('Short papers', 'Up to 4 pages of technical content'), {'short': (None, 4, None)})

    def test_minimum_and_reference_pages_are_not_limits(self):
        self.assertEqual(limits('Full-length papers (min of 5 pages, up to overall 9 pages including references)'), {'full': (None, 9, 'included')})
        self.assertEqual(limits('Full papers of up to 7 pages, plus 2 additional pages for references only.'), {'full': (None, 7, 'excluded')})

    def test_total_includes_references(self): self.assertEqual(limits('Papers must be no longer than 9 pages in total: 7 pages for the body, plus up to 2 additional pages with references.'), {'paper': (None, 9, 'included')})

    def test_camera_ready_allowance_is_not_the_submission_limit(self):
        self.assertEqual(limits('Final versions of accepted papers will be given one additional page (up to 9 pages for long papers).'), {})

    def test_unclear_limits_are_left_out(self):
        self.assertEqual(limits('Full papers: up to 8 pages', 'Full papers: up to 9 pages'), {})

    def test_limit_of_a_mixed_list(self): self.assertEqual(limits('We invite research papers, position papers, and case studies (up to 15 pages excluding references).'), {'paper': (None, 15, 'excluded')})


class ConferenceTests(unittest.TestCase):
    def test_arr_takes_papers_and_the_venue_takes_commitments(self):
        self.assertEqual(portal('https://openreview.net/group?id=aclweb.org/ACL/ARR', 'OpenReview', 'NAACL', 2027)['kind'], 'submit')
        self.assertEqual(portal('https://openreview.net/group?id=aclweb.org/NAACL/2027/Conference', '', 'NAACL', 2027)['kind'], 'commit')

    def test_instruction_pages_are_followed_and_named(self):
        pages = {'https://x.org/2027': '<title>X 2027</title><a href="/2027/submission-process">Submission Process</a><a href="/2027/workshop-submission">Workshop submission</a><a href="/2026/submit">Submit a paper</a>',
                 'https://x.org/2027/submission-process': '<title>X 2027</title><p>Papers are limited to 7 pages.</p><a href="https://cmt3.research.microsoft.com/X2027">Submit</a>'}
        out = collect({'name': 'X', 'year': 2027}, ['https://x.org/2027'], lambda u: (pages[u].encode(), 'text/html'))
        self.assertEqual((out['guide'], out['links'][0]['system'], out['items'][0]['max']), ('https://x.org/2027/submission-process', 'Microsoft CMT', 7))


class PageTests(unittest.TestCase):
    def test_page_of_another_edition_gives_no_limits(self):
        old = '<title>LoResLM 2026</title><p>Long papers of up to 8 pages.</p><a href="https://openreview.net/group?id=eacl.org/EACL/2026/Workshop/LoResLM">OpenReview</a>'
        self.assertEqual(find(old, 'https://loreslm.github.io/2026/cfp', 'EACL', 2027), {})

    def test_combine_prefers_a_link_that_names_the_edition(self):
        page = '<title>X 2027</title><a href="https://openreview.net/group?id=ccneuro.org/CCN">OpenReview</a><a href="https://openreview.net/group?id=ccneuro.org/CCN/2027/Conference">Submit</a>'
        self.assertEqual([x['url'][-8:] for x in combine([find(page, 'https://x.org/', 'CCN', 2027)])['links']], ['nference'])


if __name__ == '__main__': unittest.main()
