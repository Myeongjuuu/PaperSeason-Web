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


import workshop_lists as lists
from sync_catalog import confirms_edition,find_list,matched
from workshop_dates import extract as read_dates
class EveryVenueIsTracked(unittest.TestCase):
 def test_every_registered_conference_has_a_workshop_source(self):
  from pathlib import Path
  venues=json.loads((Path(__file__).resolve().parents[1]/'data/conferences.json').read_text(encoding='utf-8'))
  self.assertEqual({v['name'] for v in venues if v.get('kind')!='workshop'}-{f['parent'] for f in FAMILIES},set())
 def test_table_uses_the_workshop_name_and_its_own_site(self):
  html='<table><tr><th>Code</th><th>Name</th></tr><tr><td>WS01</td><td>Robust Generative AI Systems</td><td><a href="https://w.org/">https://w.org/</a></td><td>1 day</td></tr><tr><td>Tutorial</td><td><a href="https://t.org/">A tutorial on something</a></td></tr><tr><td><a href="https://m.org/">MIA</a></td><td><a href="https://m.org/">Medical Imaging Agents</a></td><td><a href="/cdn-cgi/l/email">A Person Name</a></td></tr></table>'
  self.assertEqual(lists.table(html,'https://list.org/'),[('Robust Generative AI Systems','https://w.org/'),('Medical Imaging Agents','https://m.org/')])
 def test_sections_need_a_workshop_page_and_skip_page_headings(self):
  body='<h2>Causality for Decisions</h2><p><a href="https://maps.app.goo.gl/x">Venue</a><a href="https://uni.edu/">Institute</a> <a href="https://c.org/">https://c.org/</a></p><h2>Stay in touch</h2><a href="https://s.org">x</a>'
  self.assertEqual(lists.sections('<h1>Workshops</h1>'+body,'https://list.org/',2,True),[('Causality for Decisions','https://c.org/')])
  self.assertEqual(lists.sections('<h1>Welcome</h1>'+body,'https://list.org/',2,True),[])
 def test_numbered_list_joins_site_and_shared_day(self):
  html='<h1>Satellite Workshops 2027</h1><p>All satellite workshops will take place on May 17, 2027.</p><a href="#workshop-1">Workshop 1: Voice Agents</a><p><b>Workshop 1</b>: <a href="https://v.org/">Voice Agents</a><br>Paper Submission Deadline: November 25, 2026</p>'
  self.assertEqual(lists.numbered(html,'https://i.org/s/'),[('Voice Agents','https://v.org/')])
  days,blocks,numbers=lists.numbered_details(html,2027,'https://i.org/s/')
  self.assertEqual((days['1']['date'],numbers),('2027-05-17',{'https://v.org/':'1'}));self.assertIn('November 25',blocks['1'])
 def test_calls_and_other_editions_are_not_lists(self):
  self.assertTrue(lists.is_call('<h1>Call for Workshops</h1>'))
  icra=next(f for f in FAMILIES if f['parent']=='ICRA')
  self.assertFalse(confirms_edition('<title>Workshops - IEEE ICRA 2027</title><h2>ICRA 2025 Workshops and Tutorials</h2>',icra,2027))
  self.assertTrue(confirms_edition('<title>Workshops - IEEE ICRA 2027</title>',icra,2027))
 def test_list_is_found_through_the_home_page_when_its_address_moves(self):
  pages={'https://2027.ijcai.org/':'<a href="/call-for-workshops/">Workshops</a><a href="/program/ws/">Accepted Workshops</a>','https://2027.ijcai.org/program/ws/':'<h1>IJCAI 2027 Workshops</h1><table><tr><td>W1</td><td>Planning in the Wild</td><td><a href="https://p.org">https://p.org</a></td></tr></table>'}
  def get(url):
   if url not in pages:raise OSError('404')
   return pages[url].encode(),'text/html'
  self.assertEqual(find_list(next(f for f in FAMILIES if f['parent']=='IJCAI'),2027,get)[0],'https://2027.ijcai.org/program/ws/')
class PastEditions(unittest.TestCase):
 def test_an_unregistered_edition_is_over_once_the_next_is_registered(self):
  from sync_catalog import mark_over
  groups=[{'parent':'COSYNE','year':2026,'items':[1]},{'parent':'COSYNE','year':2027,'items':[1]},{'parent':'UAI','year':2027,'items':[1]}]
  mark_over(groups,{('COSYNE',2027):{}});self.assertEqual([bool(g.get('over')) for g in groups],[True,False,False])
class StableIdentity(unittest.TestCase):
 SOURCE='https://list.org/'
 def test_a_new_address_or_a_retitled_workshop_keeps_its_id(self):
  old=[{'id':'a','title':'Workshop on Speech','url':self.SOURCE},{'id':'b','title':'Vision Workshop','url':'https://v.org/'},{'id':'c','title':'Old Name','url':'https://n.org'}]
  new=[{'id':'1','title':'Workshop on Speech','url':'https://speech.org/'},{'id':'b','title':'Vision Workshop','url':'https://v.org/'},{'id':'3','title':'Entirely Different Title','url':'http://www.n.org/'},{'id':'4','title':'Something New','url':'https://x.org/'}]
  self.assertEqual([i['id'] for i in matched(old,new,self.SOURCE)],['a','b','c','4'])
 def test_an_ambiguous_match_stays_separate(self):
  old=[{'id':'a','title':'First','url':'https://same.org/'},{'id':'b','title':'Second','url':'https://same.org/'}]
  self.assertEqual(matched(old,[{'id':'1','title':'Renamed','url':'https://same.org/'}],self.SOURCE)[0]['id'],'1')
 def test_star_and_history_survive_the_first_site_link(self):
  names=[f'Workshop on Topic {w}' for w in ('Alpha','Bravo','Gamma')];page=lambda link:'<title>Workshops - ACL 2027</title><table>'+''.join(f'<tr><td>{link(n)}</td><td>1 day</td></tr>' for n in names)+'</table>'
  pages={'https://2027.aclweb.org/program/workshops/':page(str)}
  def get(url):
   if url not in pages:raise OSError('404')
   return pages[url].encode(),'text/html'
  venues=[{'name':'ACL','year':2027,'milestones':{'conference':{'date':'2027-08-20','end':'2027-08-25'}}}]
  first=refresh({'groups':[]},venues,get,'2026-12-26T00:00:00+00:00')
  pages['https://2027.aclweb.org/program/workshops/']=page(lambda n:f'<a href="https://{n[-5:].lower()}.org/">{n}</a>')
  second=refresh(first,venues,get,'2027-01-14T00:00:00+00:00');pick=lambda d:next(g for g in d['groups'] if g['parent']=='ACL' and g['year']==2027)['items']
  self.assertEqual([i['id'] for i in pick(first)],[i['id'] for i in pick(second)]);self.assertEqual(pick(second)[0]['url'],'https://alpha.org/')
 def test_a_truncated_list_does_not_remove_workshops(self):
  page=lambda n:'<title>Workshops - EACL 2027</title>'+''.join(f'<h3><a href="https://w{i}.org/">Workshop number {i}</a></h3>' for i in range(n));size=[8]
  def get(url):
   if url!='https://2027.eacl.org/program/workshops/':raise OSError('404')
   return page(size[0]).encode(),'text/html'
  first=refresh({'groups':[]},[],get,'2026-12-26T00:00:00+00:00');size[0]=2;second=refresh(first,[],get,'2026-12-27T00:00:00+00:00')
  self.assertEqual((len(second['groups'][0]['items']),second['groups'][0]['status']),(8,'error'))
 def test_an_address_without_a_year_does_not_mix_editions(self):
  year=[2026];page=lambda:f'<title>CoRL {year[0]} - Workshops</title><h3>Accepted Workshops</h3><ul><li><a href="https://a{year[0]}.org/">Robot workshop of {year[0]}</a></li></ul>'
  def get(url):
   if url!='https://www.corl.org/program/workshops':raise OSError('404')
   return page().encode(),'text/html'
  first=refresh({'groups':[]},[],get,'2026-08-01T00:00:00+00:00');year[0]=2027;second=refresh(first,[],get,'2026-12-20T00:00:00+00:00')
  self.assertEqual({g['year']:g['items'][0]['title'] for g in second['groups']},{2026:'Robot workshop of 2026',2027:'Robot workshop of 2027'})
class AcceptedVersions(unittest.TestCase):
 MEETING={'date':'2027-05-16','end':'2027-05-21'}
 def test_a_final_paper_after_decisions_is_the_camera_ready(self):
  html='<h1>Workshop 2027</h1><ul><li>Workshop paper submission deadline: December 2, 2026</li><li>Acceptance notification: December 16, 2026</li><li>Final paper submission: 6 January 2027</li></ul>'
  self.assertEqual([(r['stage'],r['on']) for r in read_dates(html,'https://w.org/',2027,self.MEETING)],[('paper','2026-12-02'),('notification','2026-12-16'),('camera','2027-01-06')])
 def test_a_pending_milestone_does_not_take_a_neighbours_date(self):
  self.assertEqual(read_dates('<table><tr><td>TBD Author notification Test phase opens: 26 Feb 2027</td></tr></table>','https://w.org/',2027,self.MEETING),[])
