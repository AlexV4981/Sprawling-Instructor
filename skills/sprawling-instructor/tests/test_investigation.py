import importlib.util, tempfile, unittest, json
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'scripts'/'investigation.py'; spec=importlib.util.spec_from_file_location('investigation',p); j=importlib.util.module_from_spec(spec);spec.loader.exec_module(j)
class JournalTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.p=self.root/'journal.jsonl'; j.init(self.p,10,8,7)
        self.emit('issue',{'id':'hair','stage':'07','symptom':'Visible seam','acceptance':'seam removed','baseline':'original','protected':['albedo']})
        self.emit('hypothesis',{'id':'hair','hypothesis':'texture','family':'texture','claim':'painted edge','falsifier':'edge absent in raw albedo'})
        self.n=0
    def tearDown(self):self.t.cleanup()
    def state(self):return j.state(j.read(self.p))
    def evidence(self):self.n+=1;return {'path':str(self.n),'sha256':str(self.n).zfill(64)}
    def emit(self,typ,data):return j.append(self.p,typ,getattr(j,typ)(self.state(),data))
    def reserve(self,kind,method):return self.emit('reserve',{'id_issue':'hair','stage':'07','hypothesis':'texture','method':method,'expected':'test','rollback':'best','kind':kind,'evidence':self.evidence()})['seq']
    def finish(self,a,outcome,**kw):return self.emit('finish',{'attempt':a,'outcome':outcome,'evidence':self.evidence(),'conclusion':'observed',**kw})
    def confirm(self):self.finish(self.reserve('diagnosis','uv-inspection'),'diagnosis',causal_status='confirmed')
    def test_confirm_before_edit(self):
        with self.assertRaises(ValueError):self.reserve('implementation','repaint')
    def test_two_partial_improvements_not_reset(self):
        self.confirm();self.finish(self.reserve('implementation','brightness'),'partial');self.finish(self.reserve('implementation','brightness'),'partial')
        with self.assertRaises(ValueError):self.reserve('implementation','contrast')
        self.emit('extend',{'scope':'issue','target':'hair','amount':2,'actor':'human','statement':'allow additional tests','authorization':'decision1'})
        with self.assertRaises(ValueError):self.reserve('implementation','contrast')
        self.finish(self.reserve('diagnosis','albedo-isolation'),'diagnosis',causal_status='confirmed');self.finish(self.reserve('implementation','repaint'),'retained',acceptance_met=True,protected_pass=True,verification=self.evidence())
        self.emit('resolve',{'id':'hair','status':'resolved','applicability':'painted edge','limitations':'requires visible UV mask'});self.assertEqual(len(self.state()['knowledge']),1)
    def test_rejected_hypothesis(self):
        self.finish(self.reserve('diagnosis','uv-inspection'),'diagnosis',causal_status='ruled_out')
        with self.assertRaises(ValueError):self.reserve('diagnosis','lighting')
    def test_duplicate_symptom(self):
        with self.assertRaises(ValueError):self.emit('issue',{'id':'hair2','stage':'08','symptom':'Visible seam!','acceptance':'fixed','baseline':'x','protected':['color']})
    def test_pending(self):
        self.reserve('diagnosis','uv-inspection')
        with self.assertRaises(ValueError):self.reserve('diagnosis','lighting')
    def test_chain_tamper(self):
        events=j.read(self.p);events[1]['data']['symptom']='changed';self.p.write_text('\n'.join(json.dumps(x) for x in events))
        with self.assertRaises(ValueError):self.state()
    def test_repeated_diagnosis(self):
        self.confirm()
        with self.assertRaises(ValueError):self.reserve('diagnosis','uv-inspection')
    def test_retained_without_acceptance(self):
        self.confirm();a=self.reserve('implementation','repaint')
        with self.assertRaises(ValueError):self.finish(a,'retained')
