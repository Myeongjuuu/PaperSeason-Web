import unittest
from sync_catalog import extract
class WorkshopCatalog(unittest.TestCase):
 def test_names_do_not_link_different_editions(self):
  html='<h5><a href="https://example.org/">A workshop with a new name</a></h5>'
  a=extract({'parent':'ACL','year':2026,'parser':'acl','source':'https://example.org/list'},html)
  b=extract({'parent':'ACL','year':2027,'parser':'acl','source':'https://example.org/list'},html)
  self.assertNotEqual(a[0]['id'],b[0]['id'])
 def test_cvpr_reads_workshop_name_and_site_not_contact_email(self):
  html='<table><tr><td><strong>Visual research workshop</strong><a href="https://example.org/cfp">Project Page</a></td><td>VRW</td><td><a href="mailto:person@example.org">Contact</a></td></tr></table>'
  rows=extract({'parent':'CVPR','year':2026,'parser':'cvpr','source':'https://cvpr.thecvf.com/'},html)
  self.assertEqual(rows[0]['title'],'Visual research workshop');self.assertEqual(rows[0]['url'],'https://example.org/cfp')
 def test_duplicate_list_entries_do_not_duplicate_workshops(self):
  rows=extract({'parent':'NeurIPS','year':2026,'parser':'neurips','source':'https://example.org/'},'Accepted workshops<ol><li><a href="https://example.org/cfp">A named workshop</a></li><li><a href="https://example.org/cfp">A named workshop</a></li></ol>')
  self.assertEqual(len(rows),1)
 def test_unrecognized_directory_does_not_fabricate_names(self):
  self.assertEqual(extract({'parent':'ICLR','year':2027,'parser':'iclr','source':'https://example.org/'},'<h1>Coming soon</h1>'),[])


import json
from sync_catalog import FAMILIES,announcement,browser_copy,copied,finished,guidance,merge,refresh,topic

def post(title,link):return {'title':{'rendered':title},'link':link}
class NextEdition(unittest.TestCase):
 def test_announcement_is_matched_by_year_and_subject(self):
  posts=[post('Guidance for NeurIPS Workshop Proposals 2027','a'),post('Announcing the NeurIPS 2027 Affinity Workshops','b'),post('Announcing the NeurIPS 2026 Workshops','c'),post('Announcing the NeurIPS 2027 Workshops','d')]
  self.assertEqual(announcement(posts,2027),'d');self.assertIsNone(announcement(posts,2028))
  self.assertEqual(announcement([post('Announcing the ICML 2026 Workshops and Affinity Workshops','x')],2026),'x')
  self.assertEqual(announcement([post('Workshops at ICLR 2026','y')],2026),'y')
 def test_placeholder_copy_of_last_year_is_rejected(self):
  items=[{'title':f'Workshop {n}','url':f'https://w{n}.org/'} for n in range(10)];groups=[{'parent':'EMNLP','year':2026,'source':'https://2026.emnlp.org/','items':items}]
  self.assertTrue(copied(items,groups,'EMNLP'));self.assertFalse(copied([{'title':f'New {n}','url':f'https://n{n}.org/'} for n in range(10)],groups,'EMNLP'))
 def test_common_dates_come_only_from_workshop_rows(self):
  html='''<title>2027 Dates and Deadlines</title><table><tr><td>Main Conference</td><td>April 26 - 28</td></tr><tr><td>Workshops</td><td>April 29 - 30</td></tr></table>
  <table><tr><td>Paper Submission Deadline</td><td>Sep 24 '26</td></tr><tr><td>Workshop Application Deadline</td><td>Oct 09 '26</td></tr><tr><td>Suggested Submission Deadline for Workshop Contributions</td><td>Feb 01 '27</td></tr><tr><td>Mandatory Accepted Paper Notification Date</td><td>Feb 26 '27 (Anywhere on Earth)</td></tr></table>'''
  self.assertEqual([(r['stage'],r.get('on') or r['date']) for r in guidance(html,2027,'https://iclr.cc/')],[('paper','2027-02-01'),('notification','2027-02-26'),('conference','2027-04-29')])
 def test_early_list_without_sites_is_still_listed(self):
  html='<table><tr><td>The 21st Linguistic Annotation Workshop</td><td>1 day</td></tr></table>'
  self.assertEqual(extract({'parent':'ACL','year':2027,'parser':'acl','source':'https://2027.aclweb.org/program/workshops/'},html)[0]['url'],'https://2027.aclweb.org/program/workshops/')
 def test_extension_is_remembered_and_missing_stages_survive(self):
  old=[{'stage':'paper','label':'Submission deadline','on':'2026-12-23'},{'stage':'conference','label':'Workshop','date':'2027-03-13'}]
  rows=merge(old,[{'stage':'paper','label':'Submission deadline','on':'2026-12-28'}],'now')
  self.assertEqual([(r['stage'],r.get('previous'),r.get('change_kind')) for r in rows],[('paper','2026-12-23','extended'),('conference',None,None)])
  self.assertEqual(merge(rows,[{'stage':'paper','label':'Submission deadline','on':'2026-12-28'}],'later'),rows);self.assertEqual(merge(old,[],'now'),old)
 def test_topics_use_the_title_and_fall_back_to_the_parent(self):
  self.assertEqual(topic('Workshop on Robot Learning','ML'),'Robotics');self.assertEqual(topic('Language Models for Low-Resource Languages','NLP'),'NLP');self.assertEqual(topic('Neuro-symbolic AI','AI'),'AI')
 def test_finished_editions_are_not_crawled_again(self):
  from datetime import date
  g={'year':2026,'meeting':{'end':'2026-09-12'}};self.assertTrue(finished(g,date(2026,9,13)));self.assertFalse(finished(g,date(2026,9,12)))
 def test_whole_cycle_finds_a_new_edition_and_survives_an_outage(self):
  pages={'https://2027.eacl.org/program/workshops/':'<title>Workshops - EACL 2027</title><h3><a href="https://w.org/">A Workshop</a></h3>','https://w.org/':'<li>Submission deadline: December 28, 2026</li>'}
  def get(url):
   if url not in pages:raise OSError('offline')
   return pages[url].encode(),'text/html'
  venues=[{'name':'EACL','year':2027,'milestones':{'conference':{'date':'2027-03-09','end':'2027-03-14'}}}]
  first=refresh({'groups':[]},venues,get,'2026-12-26T00:00:00+00:00');item=first['groups'][0]['items'][0]
  self.assertEqual((item['dates'][0]['on'],item['site_status']),('2026-12-28','published'));self.assertNotIn('evidence',json.dumps(browser_copy(first)))
  pages.clear();second=refresh(first,venues,get,'2026-12-27T00:00:00+00:00')
  self.assertEqual(second['groups'][0]['items'][0]['dates'],item['dates']);self.assertEqual(second['groups'][0]['status'],'error')
