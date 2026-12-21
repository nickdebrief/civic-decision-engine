import os
import asyncio
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from api import governed_report_publications as stage79_publications
from unittest.mock import patch

from api import public_origin
from api import ga4_context_authority
from api.public_content.privacy_catalogue import PRIVACY_CATALOGUE, PRIVACY_ENABLED_P03, PRIVACY_ENABLED_STATUS, PRIVACY_RETURN_LABEL


def _public_html_with_legacy_fixture(html, path):
    # Existing controller tests intentionally exercise the positive case.
    return public_origin.inject_public_html_head(html, path, google_eligible=True)


def _javascript_core() -> str | None:
    """Find the local JavaScriptCore shell used by the DOM-controller test."""
    for candidate in (
        shutil.which("jsc"),
        "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc",
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def _run_generated_consent_controller(*, control: str, storage: dict | None, action: str, language: str = "en") -> dict:
    """Execute the generated controller in a synthetic DOM with no network API.

    ``appendChild`` records attempted provider-loader insertion but never fetches
    a URL.  This is DOM behavior coverage, not provider-network evidence.
    """
    shell = _javascript_core()
    if shell is None:
        raise unittest.SkipTest("JavaScriptCore shell unavailable")
    source = re.search(
        r'<script data-cde-(?:clarity-consent|analytics-preferences-clear)="1"[^>]*>(.*?)</script>',
        control,
        re.DOTALL,
    ).group(1)
    harness = r'''
var initialStorage = __STORAGE__;
var action = __ACTION__;
var console={error:function(){}};
function Element(tag) { this.tagName=tag; this.attrs={}; this.children=[]; this.handlers={}; this.hidden=false; this.removed=false; this.onload=null; this.checked=false; this.style={}; }
Element.prototype.getBoundingClientRect=function(){return {top:500}};
Element.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
Element.prototype.getAttribute=function(k){return Object.prototype.hasOwnProperty.call(this.attrs,k)?this.attrs[k]:null};
Element.prototype.addEventListener=function(type,fn){(this.handlers[type]=this.handlers[type]||[]).push(fn)};
Element.prototype.dispatch=function(type){(this.handlers[type]||[]).slice().forEach(function(fn){fn({target:this})},this)};
Element.prototype.remove=function(){this.removed=true};
Element.prototype.focus=function(){document.activeElement=this};
Element.prototype.appendChild=function(node){this.children.push(node); return node};
function descendants(root){var found=[]; (root.children||[]).forEach(function(child){found.push(child); found=found.concat(descendants(child))}); return found}
function matches(node, selector) { var match=/^([a-z]+)?(?:\[([^=\]]+)(?:="([^"]*)")?\])?$/.exec(selector); if(!match){return false}; return (!match[1]||node.tagName===match[1]) && (!match[2]||node.getAttribute(match[2])!==null) && (!match[3]||node.getAttribute(match[2])===match[3]) && !node.removed }
function find(root, selector, all){var nodes=descendants(root).filter(function(node){return matches(node,selector)}); return all?nodes:(nodes[0]||null)}
Element.prototype.querySelector=function(selector){return find(this,selector,false)};
Element.prototype.querySelectorAll=function(selector){return find(this,selector,true)};
Object.defineProperty(Element.prototype,"innerHTML",{set:function(markup){var tags=markup.match(/<[^>]+>/g)||[]; for(var i=0;i<tags.length;i++){var tag=/^<([a-z]+)/.exec(tags[i]); if(!tag){continue}; var child=new Element(tag[1]); var attrs=tags[i].match(/[^\s=>]+(?:="[^"]*")?/g)||[]; for(var j=1;j<attrs.length;j++){var parts=attrs[j].split("="); child.setAttribute(parts[0],parts.length>1?parts.slice(1).join("=").replace(/^"|"$/g,""):"")} this.children.push(child)}}});
var document={readyState:action==="dispatch-ready-twice"?"loading":"complete",handlers:{},body:new Element("body"),head:new Element("head"),documentElement:{lang:__LANGUAGE__},createElement:function(tag){return new Element(tag)},addEventListener:function(type,fn){(this.handlers[type]=this.handlers[type]||[]).push(fn)},querySelector:function(selector){return find({children:[this.head,this.body]},selector,false)},querySelectorAll:function(selector){return find({children:[this.head,this.body]},selector,true)}};
document.head.appendChild=function(node){this.children.push(node); if(node.src){attempts.push(node.src)} return node};
document.body.appendChild=function(node){this.children.push(node); return node};
var cookieWrites=[], cookies=["_ga=test","_clck=test"]; Object.defineProperty(document,"cookie",{get:function(){return cookies.join("; ")},set:function(value){cookieWrites.push(value)}});
var values=initialStorage||{}, failWrites=false; var localStorage={getItem:function(k){return Object.prototype.hasOwnProperty.call(values,k)?values[k]:null},setItem:function(k,v){if(failWrites)throw Error("storage blocked");values[k]=String(v)},removeItem:function(k){if(failWrites && action==="all-writes-fail")throw Error("storage blocked");delete values[k]}};
var attempts=[]; var reloads=0; var i18n=action==="without-i18n"?null:{TRANSLATIONS:{en:{analytics_preferences:"Privacy preferences",analytics_title:"Optional analytics",analytics_description:"desc",analytics_accept_both:"Accept both",analytics_decline_both:"Decline both",analytics_choose_separately:"Choose separately",analytics_preferences_label:"Preferences",analytics_close:"Close",analytics_ga_choice:"GA",analytics_clarity_choice:"Clarity",analytics_save_choices:"Save",analytics_privacy_notice:"Privacy",analytics_clear_preferences:"Clear analytics preferences",analytics_providers_disabled:"Disabled",analytics_provider_disabled:"Currently disabled"}}}; var window={innerHeight:800,document:document,localStorage:localStorage,location:{hostname:"consent.local",reload:function(){reloads+=1}},dataLayer:[],CDE_I18N:i18n};
window.handlers={};window.addEventListener=function(type,fn){(this.handlers[type]=this.handlers[type]||[]).push(fn)};
var location=window.location;
__SOURCE__
function click(selector){var node=document.querySelector(selector); if(!node){throw new Error("missing "+selector)} node.dispatch("click"); return node}
if(action==="ga-only"){document.querySelector("[data-cde-ga-choice]").checked=true; document.querySelector("[data-cde-clarity-choice]").checked=false; click("[data-cde-analytics-save]")}
if(action==="clarity-only"){document.querySelector("[data-cde-ga-choice]").checked=false; document.querySelector("[data-cde-clarity-choice]").checked=true; click("[data-cde-analytics-save]")}
if(action==="decline"){click("[data-cde-analytics-decline]")}
if(action==="cross-tab-withdrawal"){values["cde_optional_analytics_preferences_v2"]=JSON.stringify({v:1,expires:Date.now()+60000,ga:false,clarity:false});(window.handlers.storage||[]).forEach(function(fn){fn({key:"cde_optional_analytics_preferences_v2"})})}
if(action==="cross-tab-corruption"){values["cde_optional_analytics_preferences_v2"]="bad-json";(window.handlers.storage||[]).forEach(function(fn){fn({key:"cde_optional_analytics_preferences_v2"})})}
if(action==="write-failure"||action==="all-writes-fail"){failWrites=true;click("[data-cde-analytics-decline]")}
if(action==="save-unchanged"){click("[data-cde-clarity-preferences]"); click("[data-cde-analytics-save]")}
if(action==="dispatch-ready-twice"){(document.handlers.DOMContentLoaded||[]).forEach(function(fn){fn()});(document.handlers.DOMContentLoaded||[]).forEach(function(fn){fn()})}
if(action==="withdraw-ga"){click("[data-cde-clarity-preferences]"); document.querySelector("[data-cde-ga-choice]").checked=false; document.querySelector("[data-cde-clarity-choice]").checked=false; click("[data-cde-analytics-save]"); var pending=document.querySelector("script[data-cde-google-loader=\"1\"]"); if(pending&&pending.onload){pending.onload()}}
if(action==="dismiss-click"||action==="dismiss-escape"){
 var opener=document.querySelector("[data-cde-clarity-preferences]")||document.querySelector("[data-cde-analytics-preferences]");
 if((document.querySelector("[data-cde-clarity-dialog]")||document.querySelector("[data-cde-analytics-disabled-panel]")).hidden){opener.dispatch("click")}
 var ga=document.querySelector("[data-cde-ga-choice]");if(ga){ga.checked=!ga.checked}
 if(action==="dismiss-click"){click("[data-cde-analytics-close]")}else{(document.handlers.keydown||[]).forEach(function(fn){fn({key:"Escape",preventDefault:function(){}})})}
 var afterDismiss={hidden:(document.querySelector("[data-cde-clarity-dialog]")||document.querySelector("[data-cde-analytics-disabled-panel]")).hidden,focus:document.activeElement===opener,storage:JSON.stringify(values),reloads:reloads,cookies:cookieWrites.length,attempts:attempts.length};
 opener.dispatch("click"); var reopenedGa=ga?ga.checked:null;
}
if(action==="clear"){click("[data-cde-analytics-preferences]"); click("[data-cde-analytics-clear-preferences]")}
print(JSON.stringify({disableGoogle:window["ga-disable-G-8405RVT76Q"]===true,storageError:(document.querySelector("[data-cde-storage-error]")||{}).textContent||"",panelMaxHeight:(document.querySelector("[data-cde-clarity-dialog]")||document.querySelector("[data-cde-analytics-disabled-panel]")).style.maxHeight||null,afterDismiss:typeof afterDismiss!=="undefined"?afterDismiss:null,reopenedGa:typeof reopenedGa!=="undefined"?reopenedGa:null,attempts:attempts,reloads:reloads,storage:values,google:document.querySelectorAll("script[data-cde-google-loader=\"1\"]").length,clarity:document.querySelectorAll("script[data-cde-clarity-loader=\"1\"]").length,removedGoogle:document.head.children.filter(function(node){return node.getAttribute("data-cde-google-loader")==="1"&&node.removed}).length,removedClarity:document.head.children.filter(function(node){return node.getAttribute("data-cde-clarity-loader")==="1"&&node.removed}).length,cookieWrites:cookieWrites.length,clear:!!document.querySelector("[data-cde-analytics-clear-preferences]"),panelHidden:(document.querySelector("[data-cde-clarity-dialog]")||document.querySelector("[data-cde-analytics-disabled-panel]")).hidden,gaChoiceCount:document.querySelectorAll("[data-cde-ga-choice]").length,clarityChoiceCount:document.querySelectorAll("[data-cde-clarity-choice]").length,preferencesText:(document.querySelector("[data-cde-analytics-preferences]")||{}).textContent||""}));
'''.replace("__STORAGE__", json.dumps(storage or {})).replace("__ACTION__", json.dumps(action)).replace("__LANGUAGE__", json.dumps(language)).replace("__SOURCE__", source)
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
        script.write(harness)
        script.flush()
        completed = subprocess.run([shell, script.name], check=False, capture_output=True, text=True)
    if completed.returncode:
        raise AssertionError(completed.stderr or completed.stdout)
    return json.loads(completed.stdout)


def _run_language_startup(storage, *, unavailable=False, select=None):
    """Run the actual home-page language code in a synthetic DOM, not a browser."""
    shell = _javascript_core()
    if shell is None:
        raise unittest.SkipTest("JavaScriptCore shell unavailable")
    page = Path("api/static/index.html").read_text(encoding="utf-8")
    translations = Path("api/static/translations.js").read_text(encoding="utf-8")
    functions = page[page.index("    function t(key)"):page.index("    const describeTabBtn")]
    startup = page[page.index('    document.querySelectorAll(".lang-btn").forEach(btn => {', page.index('    const describeTabBtn')):page.index("    function switchMode(mode)")]
    harness = r'''
var window={}, values=__STORAGE__, events=[], unavailable=__UNAVAILABLE__;
__TRANSLATIONS__
var TRANSLATIONS=window.CDE_I18N.TRANSLATIONS, DEV_MODE=false;
TRANSLATIONS.en.__fallback_test_key__="English fallback";
let currentLang="en", SUPPORTED_RECORD_LANGUAGES=["en","ga","fr","de","es","pl","ro","uk"], latestReportData=null;
var langs=SUPPORTED_RECORD_LANGUAGES.map(function(lang){return {dataset:{lang:lang},active:lang==="en",classList:{toggle:function(k,v){this.owner.active=v}},addEventListener:function(k,f){this.click=f}}});
langs.forEach(function(b){b.classList.owner=b});
var root={lang:"en"}, text={textContent:TRANSLATIONS.en.hero_lead,getAttribute:function(){return "hero_lead"}}, placeholder={placeholder:"",getAttribute:function(){return "placeholder_what_happened"}};
var document={getElementById:function(){return root},querySelectorAll:function(q){return q===".lang-btn"?langs:q==="[data-i18n]"?[text]:q==="[data-i18n-placeholder]"?[placeholder]:[]},dispatchEvent:function(e){events.push(e.type)}};
function CustomEvent(type){this.type=type}
var localStorage={getItem:function(k){if(unavailable)throw Error("blocked");return values[k]||null},setItem:function(k,v){if(unavailable)throw Error("blocked");values[k]=v}};
__FUNCTIONS__
__STARTUP__
if(__SELECT__){langs.filter(function(b){return b.dataset.lang===__SELECT__})[0].click()}
print(JSON.stringify({lang:root.lang,active:langs.filter(function(b){return b.active}).map(function(b){return b.dataset.lang}),text:text.textContent,expected:TRANSLATIONS[currentLang].hero_lead,placeholder:placeholder.placeholder,events:events,storage:values,fallback:t("__fallback_test_key__")}));
'''.replace("__STORAGE__", json.dumps(storage or {})).replace("__UNAVAILABLE__", json.dumps(unavailable)).replace("__TRANSLATIONS__", translations).replace("__FUNCTIONS__", functions).replace("__STARTUP__", startup).replace("__SELECT__", json.dumps(select))
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
        script.write(harness)
        script.flush()
        result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
    if result.returncode:
        raise AssertionError(result.stderr or result.stdout)
    return json.loads(result.stdout)


class CanonicalPublicOriginTests(unittest.TestCase):
    def test_graph_status_lookup_preserves_fallback_and_interpolation(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        source = Path("api/routes/records.py").read_text(encoding="utf-8")
        match = re.search(r'    function graphText\(key, fallback\) \{.*?\n    \}', source, re.S)
        self.assertIsNotNone(match)
        catalog = Path("api/static/translations.js").read_text(encoding="utf-8")
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk", "invalid", "denied"):
            with self.subTest(language=lang):
                setup = "var window={}, localStorage={getItem:function(){" + ("throw Error('denied');" if lang == "denied" else "return " + json.dumps(lang) + ";") + "}};\n"
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
                    script.write(setup + catalog + "\n" + match.group(0) + "\nprint(JSON.stringify({value:graphText('ui_graph_counts','Conditions: {nodes} · Connections: {edges}').replace('{nodes}','3').replace('{edges}','7'),loading:graphText('ui_graph_data_loading','Loading graph data...')}));")
                    script.flush()
                    result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertIn("3", data["value"])
                self.assertIn("7", data["value"])
                self.assertNotIn("{nodes}", data["value"])
                self.assertTrue(data["loading"])

    def test_mailbox_dynamic_label_lookup_uses_saved_language_and_fallback(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        source = Path("api/routes/documents.py").read_text(encoding="utf-8")
        match = re.search(r'    function interfaceText\(key, fallback\) \{\{.*?\n    \}\}', source, re.S)
        self.assertIsNotNone(match)
        helper = match.group(0).replace("{{", "{").replace("}}", "}")
        catalog = Path("api/static/translations.js").read_text(encoding="utf-8")
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk", "invalid", "denied"):
            with self.subTest(language=lang):
                setup = "var window={}, localStorage={getItem:function(){" + ("throw Error('denied');" if lang == "denied" else "return " + json.dumps(lang) + ";") + "}};\n"
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
                    script.write(setup + catalog + "\n" + helper + "\nprint(JSON.stringify({value:interfaceText('ui_open_message','Open message'), expected:window.CDE_I18N.TRANSLATIONS[" + json.dumps(lang if lang not in ("invalid", "denied") else "en") + "].ui_open_message}));")
                    script.flush()
                    result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["value"], data["expected"])

    def test_public_route_static_translation_keys_exist_in_every_language(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write("var window={};\n" + translations + "\nprint(JSON.stringify(window.CDE_I18N.TRANSLATIONS));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        catalogs = json.loads(result.stdout)
        paths = ("archive", "associations", "collections", "documents", "records", "traceability", "transmissions")
        keys = set()
        for name in paths:
            source = Path("api/routes", name + ".py").read_text(encoding="utf-8")
            keys.update(re.findall(r'data-cde-public-(?:i18n|aria|placeholder)="(ui_[a-z0-9_]+)"', source))
        privacy = Path("api/static/privacy.html").read_text(encoding="utf-8")
        keys.update(re.findall(r'data-cde-public-(?:i18n|aria|placeholder)="(ui_[a-z0-9_]+)"', privacy))
        self.assertGreater(len(keys), 0)
        for language, catalog in catalogs.items():
            with self.subTest(language=language):
                self.assertEqual([key for key in sorted(keys) if not catalog.get(key)], [])

    def test_archive_action_translation_preserves_source_title(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            with self.subTest(lang=lang):
                setup = r'''var window={}, action={textContent:'Original',lang:'',attrs:{'data-cde-archive-action':'ui_open_record','data-cde-archive-title':'Original <evidence> & title'},getAttribute:function(k){return this.attrs[k]},setAttribute:function(k,v){this.attrs[k]=v}};
var document={readyState:'complete',documentElement:{lang:'en'},querySelectorAll:function(s){return s==='[data-cde-archive-action]'?[action]:[]}};
var localStorage={getItem:function(){return LANGUAGE}};
'''.replace("LANGUAGE", json.dumps(lang))
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
                    script.write(setup + translations + "\nprint(JSON.stringify({action:action,expected:window.CDE_I18N.TRANSLATIONS[" + json.dumps(lang) + "].ui_open_record}));")
                    script.flush()
                    result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["action"]["textContent"], data["expected"])
                self.assertEqual(data["action"]["attrs"]["aria-label"], data["expected"] + ": Original <evidence> & title")

    def test_shared_public_navigation_uses_saved_language_without_translating_evidence(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk", "invalid"):
            with self.subTest(lang=lang):
                setup = r"""var window={}, record={textContent:'Original evidence'}, link={textContent:'Records',lang:'',getAttribute:function(){return '/records'}};
var heading={textContent:'Public Document Library',lang:'',getAttribute:function(){return 'ui_nav_documents'}};
var nav={setAttribute:function(){},querySelectorAll:function(){return [link]}};
var document={readyState:'complete',documentElement:{lang:'en'},querySelectorAll:function(s){return (s==='.public-primary-navigation'||s==='.public-primary-navigation, .public-footer-links')?[nav]:s==='[data-cde-public-i18n]'?[heading]:[]}};
var localStorage={getItem:function(){return LANGUAGE}};
""".replace("LANGUAGE", json.dumps(lang))
                script_text = setup + translations + "\nprint(JSON.stringify({link:link,heading:heading,record:record,documentLang:document.documentElement.lang,catalog:window.CDE_I18N.TRANSLATIONS}));"
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
                    script.write(script_text)
                    script.flush()
                    result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                expected = lang if lang != "invalid" else "en"
                self.assertEqual(data["link"]["textContent"], data["catalog"][expected]["ui_nav_records"])
                self.assertEqual(data["heading"]["textContent"], data["catalog"][expected]["ui_nav_documents"])
                self.assertEqual(data["link"]["lang"], expected)
                self.assertEqual(data["record"]["textContent"], "Original evidence")
                self.assertEqual(data["documentLang"], "en")

    def test_breadcrumb_localization_preserves_record_text_and_language(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        setup = r"""var window={}, record={textContent:'Untranslated source title'}, list={lang:'',hasAttribute:function(){return false}};
var home={textContent:'Home',lang:'',getAttribute:function(){return '/'}};
var crumb={lang:'',closest:function(){return {getAttribute:function(){return 'en'}}},querySelector:function(){return list},querySelectorAll:function(){return [home]},setAttribute:function(k,v){this[k]=v}};
var document={readyState:'complete',documentElement:{lang:'en'},querySelectorAll:function(s){return s==='.public-breadcrumbs'?[crumb]:[]}};
var localStorage={getItem:function(){return 'de'}};
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(setup + translations + "\nprint(JSON.stringify({record:record,list:list,home:home,crumb:crumb}));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        value = json.loads(result.stdout)
        self.assertEqual(value["record"]["textContent"], "Untranslated source title")
        self.assertEqual(value["list"]["lang"], "en")
        self.assertEqual(value["home"]["textContent"], "Startseite")
        self.assertEqual(value["crumb"]["lang"], "de")

    def test_localized_document_count_preserves_numeric_value(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        setup = r"""var window={}, count={textContent:'3 published documents.',lang:'',getAttribute:function(k){return k==='data-cde-public-count'?'3':null}};
var document={readyState:'complete',querySelectorAll:function(s){return s==='[data-cde-public-count]'?[count]:[]}};
var localStorage={getItem:function(){return 'de'}};
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(setup + translations + "\nprint(JSON.stringify(count));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["textContent"], "Veröffentlichte Dokumente: 3")

    def test_localized_record_range_preserves_numbers(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        setup = r"""var window={}, range={textContent:'Showing 1–10 of 42 records',lang:'',getAttribute:function(k){return {'data-start':'1','data-end':'10','data-total':'42'}[k]}};
var document={readyState:'complete',querySelectorAll:function(s){return s==='[data-cde-public-range]'?[range]:[]}};
var localStorage={getItem:function(){return 'de'}};
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(setup + translations + "\nprint(JSON.stringify(range));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["textContent"], "Datensätze 1–10 von 42")

    def test_localized_pagination_preserves_page_numbers(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        setup = r"""var window={}, page={textContent:'Page 2 of 12',lang:'',getAttribute:function(k){return {'data-cde-page-current':'2','data-cde-page-total':'12'}[k]},hasAttribute:function(k){return k==='data-cde-page-full'}};
var document={readyState:'complete',querySelectorAll:function(s){return s==='[data-cde-page-current]'?[page]:[]}};
var localStorage={getItem:function(){return 'de'}};
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(setup + translations + "\nprint(JSON.stringify(page));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["textContent"], "Seite 2 von 12")

    def test_record_institution_labels_preserve_codes_and_unknown_values(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        setup = r"""var window={}, known={textContent:'Local Authority',lang:'',getAttribute:function(k){return {'data-cde-institution-code':'LA','data-cde-institution-mode':'label'}[k]}}, unknown={textContent:'Unchanged synthetic value',lang:'',getAttribute:function(k){return {'data-cde-institution-code':'XX','data-cde-institution-mode':'label'}[k]}};
var document={readyState:'complete',querySelectorAll:function(s){return s==='[data-cde-institution-code]'?[known,unknown]:[]}};
var localStorage={getItem:function(){return 'de'}};
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(setup + translations + "\nprint(JSON.stringify({known:known,unknown:unknown}));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        values = json.loads(result.stdout)
        self.assertEqual(values["known"]["textContent"], "Kommunalbehörde")
        self.assertEqual(values["unknown"]["textContent"], "Unchanged synthetic value")

    def test_public_index_translation_works_without_shared_navigation(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        setup = r"""var window={}, item={textContent:'Search',lang:'',getAttribute:function(){return 'ui_search'}};
var document={readyState:'complete',querySelectorAll:function(s){return s==='[data-cde-public-i18n]'?[item]:[]}};
var localStorage={getItem:function(){return 'de'}};
"""
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(setup + translations + "\nprint(JSON.stringify(item));")
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["textContent"], "Suchen")

    def test_public_interface_translation_bindings_exist_in_all_languages(self):
        shell = _javascript_core()
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        page = Path("api/static/index.html").read_text(encoding="utf-8")
        translations = Path("api/static/translations.js").read_text(encoding="utf-8")
        keys = ("ui_nav_archive", "ui_nav_records", "ui_nav_conditions", "ui_nav_patterns", "ui_nav_stats", "ui_nav_graph", "ui_nav_api_docs", "ui_nav_documents", "ui_nav_transmissions", "ui_institution_type", "ui_sequence_number", "ui_generated_reference", "ui_administration", "ui_institution_la", "ui_institution_hs", "ui_institution_fs", "ui_institution_le", "ui_institution_lg", "ui_institution_ed", "ui_institution_ho", "ui_institution_pl", "ui_institution_gv", "ui_institution_ot")
        for key in keys:
            expected_occurrences = 2 if key in ("ui_nav_archive", "ui_nav_records") else 1
            self.assertEqual(page.count('data-i18n="' + key + '"'), expected_occurrences, key)
        script_text = "var window={};\n" + translations + "\nprint(JSON.stringify(window.CDE_I18N.TRANSLATIONS));"
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write(script_text)
            script.flush()
            result = subprocess.run([shell, script.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        catalogs = json.loads(result.stdout)
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            for key in keys:
                with self.subTest(lang=lang, key=key):
                    self.assertTrue(catalogs[lang].get(key, "").strip())
        ui_keys = [key for key in catalogs["en"] if key.startswith("ui_")]
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            for key in ui_keys:
                with self.subTest(lang=lang, key=key):
                    self.assertTrue(catalogs[lang].get(key, "").strip())
                    self.assertEqual(sorted(re.findall(r"\{[A-Za-z_]+\}", catalogs[lang][key])), sorted(re.findall(r"\{[A-Za-z_]+\}", catalogs["en"][key])))
        for code in ("LA", "HS", "FS", "LE", "LG", "ED", "HO", "PL", "GV", "OT"):
            self.assertIn('<option value="' + code + '" data-i18n="ui_institution_' + code.lower() + '"', page)
        self.assertIn('<output id="strikeReferencePreview"', page)
        self.assertIn('for="strikeReferencePreview"', page)

    def test_language_selection_and_refresh_restore_all_supported_languages(self):
        for lang in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            with self.subTest(lang=lang):
                selected = _run_language_startup({}, select=lang)
                self.assertEqual(selected["storage"]["cde_lang"], lang)
                self.assertEqual(selected["events"], ["cde-i18n-applied"])
                for _ in range(2):
                    restored = _run_language_startup(selected["storage"])
                    self.assertEqual((restored["lang"], restored["active"]), (lang, [lang]))
                    self.assertEqual(restored["text"], restored["expected"])
                    self.assertTrue(restored["placeholder"])
                    self.assertEqual(restored["events"], ["cde-i18n-applied"])
                    self.assertEqual(restored["fallback"], "English fallback")

    def test_language_startup_invalid_absent_or_inaccessible_storage_is_safe(self):
        for storage, unavailable in (({}, False), ({"cde_lang": "zz"}, False), ({"cde_lang": "toString"}, False), ({"cde_lang": "de"}, True)):
            with self.subTest(storage=storage, unavailable=unavailable):
                result = _run_language_startup(storage, unavailable=unavailable)
                self.assertEqual((result["lang"], result["active"], result["events"]), ("en", ["en"], []))

    def test_language_survives_synthetic_analytics_preference_reload(self):
        controller = self._controller()
        for action in ("save-unchanged", "ga-only", "clarity-only", "decline", "withdraw-ga"):
            with self.subTest(action=action):
                storage = {"cde_lang": "de", "cde_optional_analytics_preferences_v2": json.dumps({"v": 1, "expires": int(time.time() * 1000) + 86400000, "ga": True, "clarity": True})}
                saved = _run_generated_consent_controller(control=controller, storage=storage, action=action)
                self.assertEqual(saved["reloads"], 1)
                restored = _run_language_startup(saved["storage"])
                self.assertEqual((restored["lang"], restored["active"]), ("de", ["de"]))
                self.assertEqual(restored["text"], restored["expected"])

    def asgi_get(self, path, host, query=b"", method="GET", extra_headers=()):
        from api.main import app

        messages = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "https",
            "path": path,
            "raw_path": path.encode(),
            "query_string": query,
            "headers": [(b"host", host.encode()), *extra_headers],
            "client": ("127.0.0.1", 1),
            "server": (host, 443),
        }
        asyncio.run(app(scope, receive, send))
        start = next(message for message in messages if message["type"] == "http.response.start")
        body = b"".join(message.get("body", b"") for message in messages if message["type"] == "http.response.body")
        return start, body

    def test_default_origin_is_fixed_https_domain(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                public_origin.canonical_public_origin(),
                "https://civicdecisionengine.ie",
            )

    def test_configuration_rejects_non_origin_values(self):
        for value in (
            "http://civicdecisionengine.ie",
            "https://civicdecisionengine.ie/extra",
            "https://civicdecisionengine.ie/?x=1",
        ):
            with self.subTest(value=value), patch.dict(
                os.environ,
                {public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: value},
                clear=True,
            ):
                with self.assertRaisesRegex(RuntimeError, "canonical_public_origin_invalid"):
                    public_origin.canonical_public_origin()

    def test_only_approved_aliases_redirect_to_fixed_origin(self):
        self.assertEqual(
            public_origin.public_alias_redirect_location(
                "www.civicdecisionengine.ie", "/records", b"page=2"
            ),
            "https://civicdecisionengine.ie/records?page=2",
        )
        self.assertEqual(
            public_origin.public_alias_redirect_location(
                "civic-decision-engine-production.up.railway.app", "/verify/R-1", b""
            ),
            "https://civicdecisionengine.ie/verify/R-1",
        )
        for host in (
            "civicdecisionengine.ie",
            "localhost:8000",
            "attacker.example",
        ):
            with self.subTest(host=host):
                self.assertIsNone(public_origin.public_alias_redirect_location(host, "/records", b"x=1"))

    def test_canonical_injection_uses_path_only_and_replaces_existing_tag(self):
        html = (
            b'<html><head><link rel="canonical" href="https://attacker.example/x">'
            b'<link rel="canonical" href="/records"></head><body>ok</body></html>'
        )
        result = public_origin.inject_canonical_link(html, "/records")
        self.assertEqual(result.count(b'rel="canonical"'), 1)
        self.assertIn(
            b'https://civicdecisionengine.ie/records', result
        )
        self.assertNotIn(b"attacker.example", result)

    def test_optional_analytics_controls_are_separate_default_off_masked_and_idempotent(self):
        html = (
            b'<html><head><script async src="https://www.googletagmanager.com/gtag/js?id=G-8405RVT76Q"></script>'
            b'</head><body>public content</body></html>'
        )
        disabled = _public_html_with_legacy_fixture(html, "/")
        self.assertNotIn(b"data-cde-clarity-consent", disabled)
        self.assertIn(b"data-cde-analytics-preferences-clear", disabled)
        self.assertNotIn(
            public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID,
            public_origin._ANALYTICS_PREFERENCES_CLEAR_CONTROL,
        )
        self.assertNotIn(
            public_origin.CLARITY_PROJECT_ID,
            public_origin._ANALYTICS_PREFERENCES_CLEAR_CONTROL,
        )
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            first = _public_html_with_legacy_fixture(html, "/")
            second = _public_html_with_legacy_fixture(first, "/")

        self.assertEqual(first, second)
        self.assertEqual(first.count(b'data-cde-clarity-consent="1"'), 1)
        self.assertNotIn(b'<script src="https://www.clarity.ms/tag/', first)
        self.assertIn(b"ym9fkxdm29", first)
        self.assertIn(b"data-clarity-mask", first)
        self.assertIn(b"consentv2", first)
        self.assertIn(
            b'window.clarity("consentv2",{ad_Storage:"denied",analytics_Storage:"denied"})',
            first,
        )
        self.assertNotIn(b'window.clarity("consent",false)', first)
        self.assertIn(b"data-cde-google-loader", first)
        self.assertIn(b"window.gtag(\"consent\",\"update\"", first)
        self.assertIn(
            b'window.gtag("consent","default",{analytics_storage:"granted",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"})',
            first,
        )
        self.assertIn(
            b'window.gtag("consent","update",{analytics_storage:"denied",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"})',
            first,
        )
        self.assertIn(b"eraseGoogle", first)
        self.assertIn(b"eraseClarity", first)
        self.assertIn(b"G-8405RVT76Q", first)
        self.assertIn(b"cde_optional_analytics_preferences_v2", first)
        self.assertIn(b"cde_optional_analytics_consent_v1", first)
        self.assertIn(b"maxAge=7776000000", first)
        self.assertIn(b"data-cde-ga-choice", first)
        self.assertIn(b"data-cde-clarity-choice", first)
        self.assertIn(b"data-cde-analytics-decline", first)
        self.assertIn(b"data-cde-analytics-text=\\\"analytics_description\\\"", first)
        self.assertIn(b"data-cde-ga-choice", first)
        self.assertIn(b"data-cde-clarity-choice", first)
        self.assertIn(b"data-cde-analytics-i18n", first)
        self.assertIn(b"cde-i18n-applied", first)
        self.assertIn(b"ga:!!v.ga,clarity:!!v.clarity", first)
        self.assertNotIn(b"Accept optional analytics", first)

    def _controller(self, *, clarity=True, google=True) -> str:
        environment = {
            public_origin.CLARITY_ENABLED_ENV: "1" if clarity else "0",
            public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1" if google else "0",
        }
        with patch.dict(os.environ, environment, clear=False), patch.object(
            public_origin, "_CLARITY_ELIGIBLE_PUBLIC_PATHS",
            public_origin._CLARITY_ELIGIBLE_PUBLIC_PATHS | {"/understanding-the-record"},
        ):
            html = _public_html_with_legacy_fixture(
                b"<html><head></head><body>public content</body></html>", "/understanding-the-record"
            )
        return html.decode("utf-8")

    def test_generated_controller_executes_separate_choices_refusal_and_duplicate_prevention_without_network(self):
        controller = self._controller()
        no_choice = _run_generated_consent_controller(
            control=controller, storage=None, action="none"
        )
        self.assertEqual(no_choice["attempts"], [])
        self.assertEqual((no_choice["google"], no_choice["clarity"]), (0, 0))

        ga_choice = _run_generated_consent_controller(
            control=controller, storage=None, action="ga-only"
        )
        preference = json.loads(
            ga_choice["storage"]["cde_optional_analytics_preferences_v2"]
        )
        self.assertEqual((preference["ga"], preference["clarity"]), (True, False))
        self.assertEqual(ga_choice["attempts"], [])
        self.assertEqual(ga_choice["reloads"], 1)

        revisited = _run_generated_consent_controller(
            control=controller, storage=ga_choice["storage"], action="none"
        )
        self.assertEqual(len(revisited["attempts"]), 1)
        self.assertIn("googletagmanager.com/gtag/js", revisited["attempts"][0])
        self.assertEqual((revisited["google"], revisited["clarity"]), (1, 0))

        clarity_choice = _run_generated_consent_controller(
            control=controller, storage=None, action="clarity-only"
        )
        clarity_revisited = _run_generated_consent_controller(
            control=controller, storage=clarity_choice["storage"], action="none"
        )
        self.assertEqual(len(clarity_revisited["attempts"]), 1)
        self.assertIn("clarity.ms/tag", clarity_revisited["attempts"][0])
        self.assertEqual((clarity_revisited["google"], clarity_revisited["clarity"]), (0, 1))

        duplicate_guard = _run_generated_consent_controller(
            control=controller, storage=ga_choice["storage"], action="dispatch-ready-twice"
        )
        self.assertEqual(len(duplicate_guard["attempts"]), 1)

        declined = _run_generated_consent_controller(
            control=controller, storage=None, action="decline"
        )
        self.assertEqual(declined["attempts"], [])
        self.assertEqual(declined["reloads"], 1)
        self.assertEqual(
            json.loads(declined["storage"]["cde_optional_analytics_preferences_v2"]),
            {"v": 1, "ga": False, "clarity": False, "expires": unittest.mock.ANY},
        )

    def test_generated_controller_removes_pending_loader_and_invalidates_stale_callback_on_withdrawal(self):
        controller = self._controller()
        stored = {
            "cde_optional_analytics_preferences_v2": json.dumps(
                {"v": 1, "expires": int(time.time() * 1000) + 86400000, "ga": True, "clarity": True}
            )
        }
        result = _run_generated_consent_controller(
            control=controller, storage=stored, action="withdraw-ga"
        )
        self.assertEqual(len(result["attempts"]), 2)
        self.assertEqual((result["google"], result["clarity"]), (0, 0))
        self.assertEqual(result["removedGoogle"], 1)
        self.assertEqual(result["removedClarity"], 1)
        self.assertEqual(result["reloads"], 1)
        self.assertGreater(result["cookieWrites"], 0)
        self.assertEqual(
            json.loads(result["storage"]["cde_optional_analytics_preferences_v2"])["ga"],
            False,
        )

    def test_generated_controller_fails_closed_for_malformed_or_expired_preference(self):
        controller = self._controller()
        for value in (
            "not-json",
            json.dumps({"v": 1, "expires": 1, "ga": True, "clarity": False}),
            json.dumps({"v": 1, "expires": 4102444800000, "ga": True, "clarity": False}),
            json.dumps({"v": 1, "expires": int(time.time() * 1000) + 86400000, "ga": "yes", "clarity": False}),
        ):
            with self.subTest(value=value):
                result = _run_generated_consent_controller(
                    control=controller,
                    storage={"cde_optional_analytics_preferences_v2": value},
                    action="none",
                )
                self.assertEqual(result["attempts"], [])
                self.assertEqual((result["google"], result["clarity"]), (0, 0))

    def test_identifier_free_clear_preferences_control_is_available_only_on_eligible_routes_when_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            control = _public_html_with_legacy_fixture(
                b"<html><head></head><body>public content</body></html>", "/"
            ).decode("utf-8")
            excluded = _public_html_with_legacy_fixture(
                b"<html><head></head><body>private</body></html>", "/records/R-1"
            )
        self.assertIn("data-cde-analytics-preferences-clear", control)
        self.assertNotIn(public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID, control)
        self.assertNotIn(public_origin.CLARITY_PROJECT_ID, control)
        self.assertNotIn("googletagmanager.com", control)
        self.assertNotIn("clarity.ms/tag", control)
        self.assertNotIn(b"data-cde-analytics-preferences-clear", excluded)
        cleared = _run_generated_consent_controller(
            control=control,
            storage={"cde_optional_analytics_preferences_v2": "valid-but-unneeded"},
            action="clear",
        )
        self.assertTrue(cleared["clear"])
        self.assertNotIn("cde_optional_analytics_preferences_v2", cleared["storage"])
        self.assertEqual(cleared["attempts"], [])
        self.assertEqual(cleared["reloads"], 1)

    def test_failed_consent_write_disables_current_page_without_reloading(self):
        key = "cde_optional_analytics_preferences_v2"
        grant = {key: json.dumps({"v": 1, "expires": int(time.time() * 1000) + 86400000, "ga": True, "clarity": False})}
        for action in ("write-failure", "all-writes-fail"):
            with self.subTest(action=action):
                result = _run_generated_consent_controller(
                    control=self._controller(clarity=False, google=True), storage=grant, action=action
                )
                self.assertEqual(result["reloads"], 0)
                self.assertFalse(result["panelHidden"])
                self.assertTrue(result["disableGoogle"])
                self.assertIn("could not be saved", result["storageError"])
                self.assertEqual(result["google"], 0)
                self.assertEqual(result["removedGoogle"], 1)
                self.assertEqual(key in result["storage"], action == "all-writes-fail")

    def test_cross_tab_withdrawal_stops_current_google_loader(self):
        key = "cde_optional_analytics_preferences_v2"
        grant = {key: json.dumps({"v": 1, "expires": int(time.time() * 1000) + 86400000, "ga": True, "clarity": False})}
        for action in ("cross-tab-withdrawal", "cross-tab-corruption"):
            with self.subTest(action=action):
                result = _run_generated_consent_controller(
                    control=self._controller(clarity=False, google=True), storage=grant, action=action
                )
                self.assertTrue(result["disableGoogle"])
                self.assertEqual(result["google"], 0)
                self.assertEqual(result["removedGoogle"], 1)
                self.assertEqual(result["reloads"], 0)

    def test_storage_failure_message_is_present_in_each_supported_language(self):
        for language in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            with self.subTest(language=language):
                result = _run_generated_consent_controller(
                    control=self._controller(clarity=False, google=True), storage=None,
                    action="write-failure", language=language,
                )
                self.assertTrue(result["storageError"])
                self.assertFalse(result["panelHidden"])
                self.assertEqual(result["attempts"], [])

    def test_persistent_entry_has_bounded_intrinsic_presentation(self):
        for clarity, google in ((True, True), (False, False)):
            with self.subTest(clarity=clarity, google=google):
                control = self._controller(clarity=clarity, google=google)
                self.assertIn("width:max-content", control)
                self.assertIn("max-width:calc(100vw - 2rem)", control)
                self.assertIn("overflow-wrap:anywhere", control)
                self.assertIn(".cde-analytics-entry-button:focus-visible", control)
                self.assertNotIn("left:1rem;right:1rem;justify-content:space-between", control)

    def test_dismissal_preserves_saved_consent_and_restores_focus(self):
        existing = {"cde_optional_analytics_preferences_v2": json.dumps({"v": 1, "expires": int(time.time() * 1000) + 86400000, "ga": False, "clarity": False})}
        for clarity, google in ((True, True), (False, False)):
            for action in ("dismiss-click", "dismiss-escape"):
                with self.subTest(clarity=clarity, google=google, action=action):
                    result = _run_generated_consent_controller(control=self._controller(clarity=clarity, google=google), storage=existing, action=action)
                    state = result["afterDismiss"]
                    self.assertEqual(result["panelMaxHeight"], "476px")
                    self.assertTrue(state["hidden"])
                    self.assertTrue(state["focus"])
                    self.assertEqual(json.loads(state["storage"]), existing)
                    self.assertEqual((state["reloads"], state["cookies"], state["attempts"]), (0, 0, 0))
                    if clarity and google:
                        self.assertFalse(result["reopenedGa"])

    def test_disabled_privacy_entry_is_visible_accessibly_styled_and_distinguishes_saved_preferences(self):
        with patch.dict(os.environ, {}, clear=True):
            control = _public_html_with_legacy_fixture(
                b"<html><head></head><body>public content</body></html>", "/"
            ).decode("utf-8")
        self.assertIn('data-cde-analytics-style="1"', control)
        self.assertIn('entry.className="cde-analytics-entry"', control)
        self.assertIn('href=\\"/privacy\\"', control)
        self.assertIn("analytics_providers_disabled", control)
        self.assertIn("analytics_clear_preferences", control)
        self.assertIn("max-width:calc(100vw - 2rem)", control)
        self.assertIn(":focus-visible", control)
        self.assertNotIn("gtag/js", control)
        self.assertNotIn("clarity.ms/tag", control)

    def test_active_preferences_keep_unavailable_provider_distinct_from_saved_choice(self):
        controller = self._controller(clarity=False, google=True)
        self.assertIn('choices.innerHTML=(googleEnabled?', controller)
        self.assertIn("analytics_provider_disabled", controller)
        self.assertNotIn("data-cde-clarity-choice-row", controller)

    def test_unsaved_enabled_provider_opens_separate_choices_without_loading(self):
        result = _run_generated_consent_controller(
            control=self._controller(clarity=False, google=True), storage=None, action="none"
        )
        self.assertFalse(result["panelHidden"])
        self.assertEqual(result["gaChoiceCount"], 1)
        self.assertEqual(result["clarityChoiceCount"], 0)
        self.assertEqual(result["attempts"], [])

    def test_disabled_provider_panel_opens_from_persistent_preferences_control(self):
        with patch.dict(os.environ, {}, clear=True):
            control = _public_html_with_legacy_fixture(
                b"<html><head></head><body>public content</body></html>", "/"
            ).decode("utf-8")
        result = _run_generated_consent_controller(control=control, storage=None, action="none")
        self.assertTrue(result["panelHidden"])
        self.assertTrue(result["clear"])
        self.assertIn('setAttribute("data-cde-analytics-disabled-panel","1")', control)
        self.assertIn('setAttribute("data-cde-analytics-preferences","1")', control)

    def test_disabled_preferences_control_has_visible_english_fallback_without_i18n(self):
        with patch.dict(os.environ, {}, clear=True):
            control = _public_html_with_legacy_fixture(
                b"<html><head></head><body>public content</body></html>", "/"
            ).decode("utf-8")
        result = _run_generated_consent_controller(
            control=control, storage=None, action="without-i18n"
        )
        self.assertEqual(result["preferencesText"], "Privacy preferences")

    def test_disabled_provider_has_status_but_no_consent_input(self):
        result = _run_generated_consent_controller(
            control=self._controller(clarity=False, google=True), storage=None, action="none"
        )
        self.assertEqual(result["gaChoiceCount"], 1)
        self.assertEqual(result["clarityChoiceCount"], 0)

    def test_google_control_requires_explicit_request_eligibility(self):
        html = b"<html><head></head><body>public content</body></html>"
        with patch.dict(os.environ, {public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1", public_origin.CLARITY_ENABLED_ENV: "0"}, clear=False):
            refused = public_origin.inject_public_html_head(html, "/understanding-the-record")
            allowed = public_origin.inject_public_html_head(html, "/understanding-the-record", google_eligible=True)
        self.assertNotIn(b"googletagmanager.com", refused)
        self.assertIn(b"googletagmanager.com", allowed)

    def test_asgi_google_control_refuses_cookie_and_identity_headers(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        with patch.dict(os.environ, {public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1", public_origin.CLARITY_ENABLED_ENV: "0", "CDE_GA04R3_SYNTHETIC": "0", "CDE_GA4_MP_API_SECRET": "synthetic_secret", "CDE_GA4_CONTEXT_AUTHORITY_ROOT": root.name, "CDE_GA4_SUPPORTED_RESTORE_BOUNDARY": "database_only_v1"}, clear=False):
            self.assertTrue(ga4_context_authority.establish("synthetic_secret"))
            start, body = self.asgi_get("/understanding-the-record", "civicdecisionengine.ie")
            self.assertIn(b"ga4_mp_consent.js", body)
            self.assertNotIn(b"googletagmanager.com/gtag", body)
            self.assertIn(b"no-store", dict(start["headers"])[b"cache-control"])
            for header in ((b"cookie", b"cde_admin_session=synthetic"), (b"authorization", b"Bearer synthetic"), (b"x-forwarded-user", b"synthetic")):
                with self.subTest(header=header[0]):
                    start, body = self.asgi_get("/understanding-the-record", "civicdecisionengine.ie", extra_headers=(header,))
                    self.assertEqual(start["status"], 200)
                    self.assertIn(b"no-store", dict(start["headers"])[b"cache-control"])
                    self.assertNotIn(b"googletagmanager.com/gtag", body)
                    self.assertNotIn(b"ga4_mp_consent.js", body)

    def test_information_article_has_no_case_entry_controls_or_case_storage(self):
        article = Path("api/public_content/understanding_the_record.html").read_text(encoding="utf-8").lower()
        for marker in ("<form", "<input", "<textarea", "<iframe", "cde_history", "cde_last_result"):
            with self.subTest(marker=marker):
                self.assertNotIn(marker, article)

    def test_information_page_refuses_all_cookies(self):
        with patch.dict(os.environ, {public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1", public_origin.CLARITY_ENABLED_ENV: "0", "CDE_GA04R3_SYNTHETIC": "0", "CDE_GA4_MP_API_SECRET": "synthetic_secret"}, clear=False):
            for value in (b"_ga=GA1.1.123.456", b"_ga=GA1.1.123.456; _ga_8405RVT76Q=GS2.1.s123$o1"):
                with self.subTest(accepted=value):
                    start, body = self.asgi_get("/understanding-the-record", "civicdecisionengine.ie", extra_headers=((b"cookie", value),))
                    self.assertEqual(start["status"], 200)
                    self.assertNotIn(b"ga4_mp_consent.js", body)
                    self.assertNotIn(b"googletagmanager.com/gtag", body)
            for value in (b"_ga=GA1.1.123.456; cde_admin_session=synthetic", b"unknown=synthetic", b"_ga=x; _ga=y", b"_ga=", b"_ga=x; broken"):
                with self.subTest(refused=value):
                    start, body = self.asgi_get("/understanding-the-record", "civicdecisionengine.ie", extra_headers=((b"cookie", value),))
                    self.assertEqual(start["status"], 200)
                    self.assertNotIn(b"googletagmanager.com/gtag", body)
                    self.assertNotIn(b"ga4_mp_consent.js", body)

    def test_information_analytics_is_excluded_from_home_and_query(self):
        with patch.dict(os.environ, {public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1", public_origin.CLARITY_ENABLED_ENV: "0", "CDE_GA04R3_SYNTHETIC": "0"}, clear=False):
            for path, query in (("/", b""), ("/understanding-the-record", b"q=synthetic"), ("/records", b"")):
                with self.subTest(path=path, query=query):
                    _, body = self.asgi_get(path, "civicdecisionengine.ie", query)
                    self.assertNotIn(b"googletagmanager.com/gtag", body)
                    self.assertNotIn(b"ga4_mp_consent.js", body)

    def test_google_is_limited_to_the_query_free_information_page(self):
        html = b"<html><head></head><body>public content</body></html>"
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            root = _public_html_with_legacy_fixture(html, "/")
            archive = _public_html_with_legacy_fixture(html, "/archive")
            information = _public_html_with_legacy_fixture(html, "/understanding-the-record")
        information_result = _run_generated_consent_controller(control=information.decode(), storage=None, action="none")
        root_result = _run_generated_consent_controller(
            control=root.decode(), storage=None, action="none"
        )
        archive_result = _run_generated_consent_controller(
            control=archive.decode(), storage=None, action="none"
        )
        self.assertEqual((root_result["gaChoiceCount"], root_result["clarityChoiceCount"]), (0, 1))
        self.assertEqual((information_result["gaChoiceCount"], information_result["clarityChoiceCount"]), (1, 0))
        self.assertEqual(
            (archive_result["gaChoiceCount"], archive_result["clarityChoiceCount"]),
            (0, 1),
        )
        self.assertNotIn(public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID.encode(), archive)
        self.assertIn(public_origin.CLARITY_PROJECT_ID.encode(), archive)

    def test_google_pageview_payload_uses_only_fixed_home_metadata(self):
        control = self._controller(clarity=False, google=True)
        self.assertIn(
            'var pageLocation="https://civicdecisionengine.ie/understanding-the-record",'
            'pageTitle="Understanding the Record";',
            control,
        )
        self.assertIn("send_page_view:false", control)
        self.assertIn('window.gtag("set","cookie_expires",3600)', control)
        self.assertIn("allow_google_signals:false", control)
        self.assertIn("allow_ad_personalization_signals:false", control)
        self.assertLess(
            control.index('window.gtag("set",{send_page_view:false})'),
            control.index('window.gtag("js",new Date())'),
        )
        self.assertIn('page_referrer:"",ignore_referrer:true', control)
        self.assertIn(
            'window.gtag("event","page_view",{page_location:pageLocation,'
            'page_title:pageTitle,page_referrer:"",ignore_referrer:true})',
            control,
        )
        self.assertNotIn("document.location", control)
        self.assertNotIn("document.referrer", control)
        self.assertNotIn("document.title", control)

    def test_home_page_does_not_emit_custom_analytics_event_metadata(self):
        source = Path("api/static/index.html").read_text(encoding="utf-8")
        self.assertIn("function trackEvent(_eventName, _params = {})", source)
        self.assertNotIn('gtag("event", eventName', source)

    def test_privacy_notice_status_is_configuration_aware_without_identifiers(self):
        with patch.dict(os.environ, {}, clear=True):
            disabled = public_origin.privacy_notice_google_analytics_status()
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            enabled = public_origin.privacy_notice_google_analytics_status()
        self.assertIn("Google Analytics loading is currently disabled", disabled)
        self.assertIn("Google Analytics loading is enabled only", enabled)
        self.assertNotIn(public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID, enabled)
        self.assertNotIn(public_origin.CLARITY_PROJECT_ID, enabled)

    def test_privacy_notice_status_fails_closed_for_incomplete_test_identifiers(self):
        environment = {
            public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.ANALYTICS_TEST_MODE_ENV: "1",
            public_origin.ANALYTICS_TEST_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            public_origin.CLARITY_ENABLED_ENV: "1",
        }
        with patch.dict(os.environ, environment, clear=True):
            status = public_origin.privacy_notice_google_analytics_status()
        self.assertIn("Google Analytics loading is currently disabled", status)

    def test_explicit_test_mode_uses_only_valid_nonproduction_identifiers(self):
        test_origin = "https://analytics-test.example.test"
        google_id = "G-TEST1234"
        clarity_id = "abc123def4"
        environment = {
            public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: test_origin,
            public_origin.ANALYTICS_TEST_MODE_ENV: "1",
            public_origin.ANALYTICS_TEST_ORIGIN_ENV: test_origin,
            public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: google_id,
            public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: clarity_id,
            public_origin.CLARITY_ENABLED_ENV: "1",
            public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
        }
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(
                public_origin.analytics_identifier_configuration(),
                (google_id, clarity_id),
            )
            result = _public_html_with_legacy_fixture(
                b"<html><head></head><body>synthetic</body></html>", "/understanding-the-record"
            )
            clarity_result = _public_html_with_legacy_fixture(
                b"<html><head></head><body>synthetic</body></html>", "/"
            )

        self.assertIn(google_id.encode(), result)
        self.assertIn(clarity_id.encode(), clarity_result)
        self.assertNotIn(public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID.encode(), result)
        self.assertNotIn(public_origin.CLARITY_PROJECT_ID.encode(), result)
        self.assertLess(
            result.index(b'window.gtag("consent","default"'),
            result.index(b'window.gtag("config","G-TEST1234"'),
        )
        self.assertLess(
            result.index(b'window.gtag("config","G-TEST1234"'),
            result.index(b"gtag/js?id=G-TEST1234"),
        )

    def test_invalid_test_mode_never_falls_back_to_production_identifiers(self):
        baseline = {
            public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.ANALYTICS_TEST_MODE_ENV: "1",
            public_origin.ANALYTICS_TEST_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: "G-TEST1234",
            public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: "abc123def4",
            public_origin.CLARITY_ENABLED_ENV: "1",
            public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
        }
        invalid = (
            {},
            {public_origin.ANALYTICS_TEST_ORIGIN_ENV: "https://["},
            {public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: "bad\";alert(1)//"},
            {public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: "bad<script>"},
            {
                public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID
            },
            {public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: public_origin.CLARITY_PROJECT_ID},
            {public_origin.ANALYTICS_TEST_ORIGIN_ENV: "https://other-test.example.test"},
        )
        for override in invalid:
            with self.subTest(override=override):
                environment = {**baseline, **override}
                if not override:
                    environment.pop(public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV)
                with patch.dict(os.environ, environment, clear=True):
                    self.assertEqual(public_origin.analytics_identifier_configuration(), (None, None))
                    result = _public_html_with_legacy_fixture(
                        b"<html><head></head><body>synthetic</body></html>", "/"
                    )
                self.assertNotIn(b"data-cde-clarity-consent", result)
                self.assertNotIn(public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID.encode(), result)
                self.assertNotIn(public_origin.CLARITY_PROJECT_ID.encode(), result)

    def test_malformed_analytics_test_origin_does_not_break_information_page(self):
        environment = {
            public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.ANALYTICS_TEST_MODE_ENV: "1",
            public_origin.ANALYTICS_TEST_ORIGIN_ENV: "https://[",
            public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: "G-TEST1234",
            public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: "abc123def4",
            public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            public_origin.CLARITY_ENABLED_ENV: "0",
        }
        with patch.dict(os.environ, environment, clear=True):
            start, body = self.asgi_get("/understanding-the-record", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 200)
        self.assertNotIn(b"googletagmanager.com/gtag", body)

    def test_test_mode_rejects_production_origins_and_known_aliases(self):
        for origin in (
            "https://civicdecisionengine.ie",
            "https://www.civicdecisionengine.ie",
            "https://civic-decision-engine-production.up.railway.app",
            "https://civicdecisionengine.ie.example.test",
            "https://civic-decision-engine-production.up.railway.app.example.test",
        ):
            with self.subTest(origin=origin), patch.dict(
                os.environ,
                {
                    public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: origin,
                    public_origin.ANALYTICS_TEST_MODE_ENV: "1",
                    public_origin.ANALYTICS_TEST_ORIGIN_ENV: origin,
                    public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: "G-TEST1234",
                    public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: "abc123def4",
                },
                clear=True,
            ):
                self.assertEqual(public_origin.analytics_identifier_configuration(), (None, None))

    def test_request_host_and_forwarded_host_cannot_select_test_identifiers(self):
        environment = {
            public_origin.CANONICAL_PUBLIC_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.ANALYTICS_TEST_MODE_ENV: "1",
            public_origin.ANALYTICS_TEST_ORIGIN_ENV: "https://analytics-test.example.test",
            public_origin.ANALYTICS_TEST_GOOGLE_MEASUREMENT_ID_ENV: "G-TEST1234",
            public_origin.ANALYTICS_TEST_CLARITY_PROJECT_ID_ENV: "abc123def4",
            public_origin.CLARITY_ENABLED_ENV: "1",
            public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
        }
        with patch.dict(os.environ, environment, clear=True):
            _, body = self.asgi_get(
                "/understanding-the-record",
                "civicdecisionengine.ie",
                extra_headers=((b"x-forwarded-host", b"attacker.example"),),
            )

        self.assertNotIn(b"ga4_public_parent.js", body)
        self.assertNotIn(b"G-TEST1234", body)
        self.assertNotIn(b"abc123def4", body)
        self.assertNotIn(public_origin.GOOGLE_ANALYTICS_MEASUREMENT_ID.encode(), body)
        self.assertNotIn(public_origin.CLARITY_PROJECT_ID.encode(), body)
        with patch.dict(os.environ, environment, clear=True):
            start, status = self.asgi_get('/_public-analytics-status', 'civicdecisionengine.ie')
        self.assertEqual(start['status'], 200)
        self.assertIn(b'"enabled":false', status)

    def test_optional_analytics_preference_schema_fails_closed_for_legacy_or_invalid_values(self):
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            result = _public_html_with_legacy_fixture(
                b"<html><head></head><body>ok</body></html>", "/"
            )
        self.assertIn(b"JSON.parse(raw)", result)
        self.assertIn(b"v.v!==1", result)
        self.assertIn(b"v.expires<=Date.now()", result)
        self.assertIn(b"typeof v.ga!==\"boolean\"", result)
        self.assertIn(b"typeof v.clarity!==\"boolean\"", result)
        self.assertIn(b"window.localStorage.removeItem(legacyKey)", result)
        self.assertIn(b"stop(null,{ga:false,clarity:false})", result)
        self.assertLess(
            result.index(b"window.gtag(\"consent\",\"default\""),
            result.index(b"window.gtag(\"config\""),
        )
        self.assertLess(
            result.index(b"q(\"consentv2\",{ad_Storage:\"denied\",analytics_Storage:\"granted\"})"),
            result.index(b"https://www.clarity.ms/tag/"),
        )
        self.assertIn(b"if(current){load(current);hide()}else if(googleEnabled||clarityEnabled){showChoices()}else{hide()}", result)

    def test_google_withdrawal_erases_observed_domain_scoped_cookie_variants_before_reload(self):
        """GA withdrawal must expire host and domain cookie scopes, not just host scope.

        The isolated-provider test observed ``_ga`` cookies scoped to the
        leading-dot test hostname and ``/``.  This verifies the actual ASGI
        response carries deletion attempts for that scope as well as host-only
        cookies and that the GA-only branch is ordered before the clean reload.
        """
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            start, result = self.asgi_get("/", "civicdecisionengine.ie")

        self.assertEqual(start["status"], 200)
        self.assertIn(b'var labels=location.hostname.split("."),scopes=[""]', result)
        self.assertIn(b'scopes.push(";domain="+d,";domain=."+d)', result)
        self.assertIn(b'Max-Age=0;path=/"+scope+";SameSite=Lax', result)
        self.assertIn(b'function eraseGoogle(){erase(/^_ga(?:_|$)/)}', result)
        self.assertIn(b'removeLoaders("script[data-cde-google-loader=', result)
        self.assertIn(b'eraseGoogle();if(typeof window.gtag==="function")', result)
        self.assertIn(b'if(!next.clarity){removeLoaders("script[data-cde-clarity-loader=', result)
        self.assertIn(b'if(typeof window.clarity==="function")', result)
        self.assertLess(
            result.index(b'removeLoaders("script[data-cde-google-loader='),
            result.index(b'window.location.reload()'),
        )

    def test_ga_can_be_consent_gated_while_clarity_remains_disabled(self):
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "0",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            result = _public_html_with_legacy_fixture(
                b"<html><head></head><body>ok</body></html>", "/understanding-the-record"
            )
        self.assertIn(b"googleEnabled=true", result)
        self.assertIn(b"clarityEnabled=false", result)
        self.assertNotIn(b'<script src="https://www.googletagmanager.com/', result)

    def test_clarity_control_is_excluded_from_private_dynamic_and_query_pages(self):
        html = b"<html><head></head><body>ok</body></html>"
        for path in (
            "/admin",
            "/api/docs",
            "/records",
            "/records/R-1",
            "/verify/R-1",
            "/documents/D-1",
            "/governed-reports/gr-1.json",
        ):
            with self.subTest(path=path):
                result = _public_html_with_legacy_fixture(html, path)
                self.assertNotIn(b"data-cde-clarity-consent", result)

        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            start, body = self.asgi_get("/", "civicdecisionengine.ie", b"sensitive=1")
            self.assertEqual(start["status"], 200)
            self.assertNotIn(b"data-cde-clarity-consent", body)

    def test_orientation_route_preserves_accepted_english_content_and_public_origin(self):
        start, body = self.asgi_get("/understanding-the-record", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 200)
        text = body.decode("utf-8")
        self.assertIn('href="https://civicdecisionengine.ie/understanding-the-record"', text)
        self.assertIn('<article lang="en">', text)
        self.assertNotIn("DOCUMENTARY DRAFT FOR FOUNDER CONSIDERATION", text)
        self.assertNotIn("Part B — Documentary provenance", text)
        self.assertNotIn("data-cde-clarity-consent", text)
        self.assertTrue(public_origin.is_google_analytics_eligible_public_path("/understanding-the-record"))
        self.assertTrue(public_origin.is_public_indexable_path("/understanding-the-record"))
        class ArticleText(HTMLParser):
            def __init__(self):
                super().__init__(); self.active = False; self.title = False; self.parts = []
            def handle_starttag(self, tag, attrs):
                if tag == "article": self.active = True
                if self.active and tag == "h1": self.title = True
            def handle_endtag(self, tag):
                if tag == "h1": self.title = False
                if tag == "article": self.active = False
            def handle_data(self, data):
                if self.active and not self.title and data.strip(): self.parts.append(data.strip())
        parser = ArticleText(); parser.feed(text)
        self.assertEqual(hashlib.sha256("\n".join(parser.parts).encode()).hexdigest(),
                         "ae107a95981f2088af4bd8c4cbaec251daa9b35a59dd1aeaff8e67f25c7485f2")
        self.assertIn('href="/understanding-the-record" data-i18n="ui_understanding_record"',
                      Path("api/static/index.html").read_text(encoding="utf-8"))

    def test_only_explicit_public_paths_are_indexable(self):
        for path in ("/", "/records", "/determinations", "/verify/R-1"):
            with self.subTest(path=path):
                self.assertTrue(public_origin.is_public_indexable_path(path))
        for path in ("/admin", "/api/admin/records", "/health", "/api/records"):
            with self.subTest(path=path):
                self.assertFalse(public_origin.is_public_indexable_path(path))

    def test_governed_report_review_and_artifact_paths_are_not_public_or_indexable(self):
        for path in (
            "/governed-reports",
            "/governed-reports/",
            "/governed-reports/1",
            "/governed-reports/1/",
            "/governed-reports/1/artifacts/2",
            "/governed-reports/1/reviews",
            "/governed-reports/1/eligibility",
            "/governed-reports/gr-1.json/anything",
            "/governed-reports/gr-0.json",
            "/governed-reports/gr-01.json",
            "/governed-reports/gr-identifier.json",
            "/governed-reports/1.json",
            "/governed-reports/gr-1.pdf",
            "/governed-reports/gr-1%2Fartifacts%2F2.json",
            "/governed-reports/gr-1.json/../artifacts/2",
            "/admin/governed-reports/1/publication-reviews",
            "/api/admin/session/governed-reports/1/publication-reviews",
        ):
            with self.subTest(path=path):
                self.assertFalse(public_origin.is_public_indexable_path(path))
        start, body = self.asgi_get("/governed-reports/1", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 404)
        self.assertNotIn(b"governed", body.lower())

    def test_exact_stage79_machine_readable_publication_path_is_indexable(self):
        for path in (
            "/governed-reports/gr-1.json",
            "/governed-reports/gr-42.json",
        ):
            with self.subTest(path=path):
                self.assertTrue(public_origin.is_public_indexable_path(path))
                self.assertEqual(
                    public_origin.canonical_url(path),
                    f"https://civicdecisionengine.ie{path}",
                )

    def test_asgi_redirects_only_public_aliases_and_preserves_path_query(self):
        start, _ = self.asgi_get("/records", "www.civicdecisionengine.ie", b"page=2")
        headers = dict(start["headers"])
        self.assertEqual(start["status"], 308)
        self.assertEqual(headers[b"location"], b"https://civicdecisionengine.ie/records?page=2")

        start, _ = self.asgi_get("/verify/R-1", "civic-decision-engine-production.up.railway.app")
        self.assertEqual(start["status"], 308)
        self.assertEqual(
            dict(start["headers"])[b"location"],
            b"https://civicdecisionengine.ie/verify/R-1",
        )

    def test_asgi_canonical_and_local_hosts_serve_root_with_fixed_metadata(self):
        for host in ("civicdecisionengine.ie", "localhost:8000", "attacker.example"):
            with self.subTest(host=host):
                start, body = self.asgi_get("/", host)
                self.assertEqual(start["status"], 200)
                self.assertEqual(body.count(b'rel="canonical"'), 1)
                self.assertIn(b'https://civicdecisionengine.ie/"', body)
                self.assertNotIn(b"data-cde-clarity-consent", body)

    def test_public_documents_and_graph_have_canonical_metadata_and_descriptions(self):
        for path in ("/documents", "/graph"):
            with self.subTest(path=path):
                start, body = self.asgi_get(path, "civicdecisionengine.ie")
                self.assertEqual(start["status"], 200)
                self.assertEqual(body.count(b'rel="canonical"'), 1)
                self.assertIn(f"https://civicdecisionengine.ie{path}".encode(), body)
                self.assertIn(b'<meta name="description"', body)

        _, graph_body = self.asgi_get("/graph", "civicdecisionengine.ie")
        self.assertIn(b"Condition Graph requires JavaScript", graph_body)
        self.assertIn(b'href="/patterns"', graph_body)

    def test_asgi_renders_one_default_off_separate_analytics_control_only_when_enabled(self):
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            start, body = self.asgi_get("/", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 200)
        self.assertEqual(body.count(b'data-cde-clarity-consent="1"'), 1)
        self.assertNotIn(b'<script src="https://www.clarity.ms/tag/', body)
        self.assertIn(b"analytics_decline_both", body)
        self.assertIn(b"analytics_preferences", body)
        self.assertIn(b"aria-labelledby", body)
        self.assertNotIn(b'<script async src="https://www.googletagmanager.com/', body)
        self.assertIn(b"data-cde-google-loader", body)

    def test_optional_analytics_strings_are_complete_for_every_supported_language(self):
        source = Path("api/static/translations.js").read_text(encoding="utf-8")
        for language in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            with self.subTest(language=language):
                block_start = source.index(f"    {language}: {{")
                next_start = source.find("\n    },\n\n    ", block_start)
                block = source[block_start : next_start if next_start != -1 else None]
                for key in (
                    "analytics_description",
                    "analytics_description_ga_only",
                    "analytics_decline_both",
                    "analytics_preferences",
                    "analytics_preferences_label",
                    "analytics_close",
                    "analytics_clear_preferences",
                    "analytics_providers_disabled",
                    "analytics_provider_disabled",
                    "analytics_ga_choice",
                    "analytics_clarity_choice",
                    "analytics_save_choices",
                    "analytics_privacy_notice",
                    "privacy_notice",
                ):
                    self.assertIn(f"{key}:", block)

    def test_analytics_banner_text_requires_operational_enablement_and_choice_in_every_language(self):
        source = Path("api/static/translations.js").read_text(encoding="utf-8")
        self.assertNotIn("Both are off unless you choose them.", source)
        for language in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            with self.subTest(language=language):
                block_start = source.index(f"    {language}: {{")
                next_start = source.find("\n    },\n\n    ", block_start)
                block = source[block_start : next_start if next_start != -1 else None]
                description = re.search(
                    r'analytics_description:\s+"([^"]+)"', block
                )
                self.assertIsNotNone(description)
                self.assertIn("CDE", description.group(1))

    def test_optional_analytics_ui_has_equal_choice_actions_and_privacy_notice_link(self):
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
            },
            clear=False,
        ):
            result = _public_html_with_legacy_fixture(
                b"<html><head></head><body>ok</body></html>", "/"
            )
        self.assertEqual(result.count(b'class=\\"cde-analytics-action\\"'), 2)
        self.assertEqual(result.count(b"data-cde-analytics-decline data-cde-analytics-text"), 1)
        self.assertIn(b"else if(googleEnabled||clarityEnabled){showChoices()}", result)
        self.assertIn(b"data-cde-analytics-choice-list", result)
        self.assertIn(b"choices.innerHTML=(googleEnabled?", result)
        self.assertIn(b'href=\\"/privacy\\"', result)
        self.assertIn(b"analytics_privacy_notice", result)

    def test_privacy_notice_is_public_but_outside_analytics_eligibility(self):
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "0",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "0",
            },
            clear=False,
        ):
            start, body = self.asgi_get("/privacy", "civicdecisionengine.ie")

        self.assertEqual(start["status"], 200)
        self.assertIn(b"Optional analytics status", body)
        self.assertIn(b"Privacy and user choice", body)
        self.assertIn(
            b"does not depend on tracking or on your analytics choices", body
        )
        self.assertIn(
            b"does not undo information already collected by a provider", body
        )
        self.assertIn(b"separate operational enablement", body)
        self.assertIn(b"Microsoft Clarity \xe2\x80\x94 disabled", body)
        self.assertIn(b"Consent applies only to the current page document", body)
        self.assertNotIn(b"temporary validation", body)
        self.assertIn(b"Controller: Nick Moloney", body)
        self.assertIn(b"nickdebrief@gmail.com", body)
        self.assertIn(b"old saved choices are ignored", body)
        self.assertNotIn(b"data-cde-clarity-consent", body)
        self.assertNotIn(b"googletagmanager.com/gtag/js", body)
        self.assertNotIn(b"clarity.ms/tag/", body)
        self.assertFalse(public_origin.is_clarity_eligible_public_path("/privacy"))
        self.assertIn((b"cache-control", b"no-store"), start["headers"])

    def test_privacy_notice_renders_every_complete_language_package_in_both_google_states(self):
        for enabled in (False, True):
            environment = {
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1" if enabled else "0",
                "CDE_GA4_MP_API_SECRET": "synthetic_secret" if enabled else "",
            }
            with patch.dict(os.environ, environment, clear=False):
                for language in ("en", *PRIVACY_CATALOGUE):
                    with self.subTest(enabled=enabled, language=language):
                        start, body = self.asgi_get("/privacy", "civicdecisionengine.ie", query=f"lang={language}".encode("ascii"))
                        rendered = body.decode("utf-8")
                        rendered_text = unescape(re.sub(r"<[^>]+>", "", rendered))
                        self.assertEqual(start["status"], 200)
                        self.assertIn(f'<html lang="{language}">', rendered)
                        self.assertEqual(rendered.count("<!-- P-"), 16)
                        if language == "en":
                            status = ("Google Analytics measurement is enabled only on approved query-free public HTML route families after a valid affirmative choice."
                                      if enabled else
                                      "Google Analytics is currently disabled; measurement requires both a valid affirmative choice and a separate operational enablement.")
                            self.assertIn(status, rendered_text)
                            self.assertIn("Microsoft Clarity is disabled.", rendered_text)
                        else:
                            units = PRIVACY_CATALOGUE[language]
                            rendered_units = dict(units)
                            if enabled:
                                rendered_units["P-03"] = PRIVACY_ENABLED_P03[language]
                            for unit in (f"P-{number:02d}" for number in range(1, 9)):
                                for fragment in rendered_units[unit]:
                                    if enabled and unit == "P-01" and fragment == units[unit][2]:
                                        self.assertNotIn(fragment, rendered_text)
                                    else:
                                        self.assertIn(fragment, rendered_text)
                            status = PRIVACY_ENABLED_STATUS[language] if enabled else units["P-01"][2]
                            self.assertIn(status, rendered_text)
                            self.assertIn(units["P-01"][3], rendered_text)
                            self.assertNotIn("Privacy and user choice", rendered)
                            self.assertIn(f"<title>{units['P-01'][0]} — Civic Decision Engine</title>", rendered)
                            self.assertIn(f">{PRIVACY_RETURN_LABEL[language]}</a>", rendered)
                        self.assertIn('href="mailto:nickdebrief@gmail.com"', rendered)
                        self.assertIn('href="https://business.safety.google/adsprocessorterms/"', rendered)

    def test_privacy_notice_preserves_english_for_unsupported_language(self):
        for enabled in (False, True):
            environment = {
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1" if enabled else "0",
                "CDE_GA4_MP_API_SECRET": "synthetic_secret" if enabled else "",
            }
            with patch.dict(os.environ, environment, clear=False), self.subTest(enabled=enabled):
                start, body = self.asgi_get("/privacy", "civicdecisionengine.ie", query=b"lang=xx")
                self.assertEqual(start["status"], 200)
                self.assertIn(b'<html lang="en">', body)
                self.assertIn(b"Privacy and user choice", body)

    def test_privacy_notice_does_not_fallback_for_an_incomplete_supported_package(self):
        with patch.dict(PRIVACY_CATALOGUE["ga"], {"P-08": ()}):
            start, body = self.asgi_get("/privacy", "civicdecisionengine.ie", query=b"lang=ga")
        self.assertEqual(start["status"], 503)
        self.assertEqual(body, b"")

    def test_privacy_notice_fails_closed_when_enabled_status_translation_is_incomplete(self):
        with patch.dict(PRIVACY_ENABLED_STATUS, {"ga": ""}):
            start, body = self.asgi_get("/privacy", "civicdecisionengine.ie", query=b"lang=ga")
        self.assertEqual(start["status"], 503)
        self.assertEqual(body, b"")

    def test_privacy_notice_enabled_google_status_retains_disabled_clarity_notice(self):
        with patch.dict(
            os.environ,
            {
                public_origin.CLARITY_ENABLED_ENV: "1",
                public_origin.GOOGLE_ANALYTICS_ENABLED_ENV: "1",
                "CDE_GA4_MP_API_SECRET": "synthetic_secret",
            },
            clear=False,
        ):
            start, body = self.asgi_get("/privacy", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 200)
        self.assertIn(b"Google Analytics measurement is enabled only", body)
        self.assertIn(b"Microsoft Clarity is disabled", body)
        self.assertIn(b"Microsoft Clarity \xe2\x80\x94 disabled", body)
        self.assertIn(b"Microsoft Clarity is currently disabled", body)
        self.assertNotIn(b"Google Analytics is currently disabled", body)
        self.assertIn(b"through CDE\xe2\x80\x99s server", body)
        self.assertIn(b"It does not send an actual URL, raw referrer, query string, fragment, language selection", body)
        self.assertNotIn(b"CDE does not enable enhanced measurement", body)

    def test_privacy_notice_link_is_present_in_the_public_footer(self):
        source = Path("api/static/index.html").read_text(encoding="utf-8")
        self.assertIn('href="/privacy" data-i18n="privacy_notice"', source)

    def test_public_navigation_carries_a_selected_language_to_privacy(self):
        source = Path("api/static/translations.js").read_text(encoding="utf-8")
        self.assertIn('new URLSearchParams(window.location.search).get("lang")', source)
        self.assertIn('if (supported.includes(requested)) lang = requested;', source)
        self.assertIn('el.setAttribute("href", "/privacy?lang=" + encodeURIComponent(lang))', source)

    def test_root_has_no_historical_unconditional_google_analytics_loader(self):
        start, body = self.asgi_get("/", "civicdecisionengine.ie")

        self.assertEqual(start["status"], 200)
        self.assertNotIn(b"googletagmanager.com/gtag/js", body)
        self.assertNotIn(b'gtag("config"', body)
        self.assertNotIn(b"G-8405RVT76Q", body)

    def test_public_export_and_qr_dependencies_are_local_versioned_assets(self):
        source = Path("api/static/index.html").read_text(encoding="utf-8")
        assets = {
            "/static/vendor/html2canvas-1.4.1.min.js": "html2canvas-1.4.1.min.js",
            "/static/vendor/jspdf-2.5.1.umd.min.js": "jspdf-2.5.1.umd.min.js",
            "/static/vendor/qrcodejs-1.0.0.min.js": "qrcodejs-1.0.0.min.js",
        }
        self.assertNotIn("cdnjs.cloudflare.com", source)
        for url, filename in assets.items():
            with self.subTest(url=url):
                self.assertIn(f'src="{url}"', source)
                self.assertTrue((Path("api/static/vendor") / filename).is_file())

        start, body = self.asgi_get("/", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 200)
        for url in assets:
            self.assertIn(url.encode(), body)

    def test_indexnow_ownership_key_is_fixed_text_and_respects_host_policy(self):
        key = "199f69ef74214688b3aff215441ae226"
        path = f"/{key}.txt"

        start, body = self.asgi_get(path, "civicdecisionengine.ie")
        headers = dict(start["headers"])
        self.assertEqual(start["status"], 200)
        self.assertEqual(body, key.encode("ascii"))
        self.assertTrue(headers[b"content-type"].startswith(b"text/plain"))
        self.assertNotIn(b"location", headers)

        head_start, _ = self.asgi_get(path, "civicdecisionengine.ie", method="HEAD")
        self.assertEqual(head_start["status"], 200)
        self.assertTrue(
            dict(head_start["headers"])[b"content-type"].startswith(b"text/plain")
        )

        for host in (
            "www.civicdecisionengine.ie",
            "civic-decision-engine-production.up.railway.app",
        ):
            with self.subTest(host=host):
                start, _ = self.asgi_get(path, host, b"source=alias")
                self.assertEqual(start["status"], 308)
                self.assertEqual(
                    dict(start["headers"])[b"location"],
                    f"https://civicdecisionengine.ie{path}?source=alias".encode("ascii"),
                )

        start, body = self.asgi_get(f"{path}/extra", "civicdecisionengine.ie")
        self.assertEqual(start["status"], 404)
        self.assertNotIn(key.encode("ascii"), body)


class OrientationTranslationIntegrityTests(unittest.TestCase):
    def test_orientation_has_no_page_local_language_selector(self):
        html = Path("api/public_content/understanding_the_record.html").read_text(encoding="utf-8")
        self.assertNotIn('class="lang-bar"', html)
        self.assertNotIn('class="lang-btn', html)
        self.assertNotIn('data-lang=', html)

    def test_french_finding_is_not_described_as_a_decision(self):
        asset = Path("api/static/translations.js").read_text(encoding="utf-8")
        marker = "window.CDE_I18N.ORIENTATION_TRANSLATIONS = "
        translations = json.JSONDecoder().raw_decode(asset[asset.index(marker) + len(marker):])[0]
        finding = dict(translations["fr"])["d5ac25c986628f2a5913"]
        self.assertIn("Une constatation est une conclusion", finding)
        self.assertNotIn("Une conclusion est une décision", finding)

    def test_source_derived_ids_and_all_language_mappings(self):
        asset = Path("api/static/translations.js").read_text(encoding="utf-8")
        def data(name):
            start = asset.index("window.CDE_I18N." + name + " = ")
            start = asset.index("= ", start) + 2
            return json.JSONDecoder().raw_decode(asset[start:])[0]

        source = data("ORIENTATION_SOURCE")
        translations = data("ORIENTATION_TRANSLATIONS")
        self.assertEqual(set(translations), {"ga", "fr", "de", "es", "pl", "ro", "uk"})
        self.assertEqual(len(source), 31)
        ids = []
        for identifier, tag, text in source:
            expected = hashlib.sha256((tag + "\0" + text).encode()).hexdigest()[:20]
            self.assertEqual(identifier, expected)
            ids.append(identifier)
        self.assertEqual(len(set(ids)), len(ids))
        for language, entries in translations.items():
            with self.subTest(language=language):
                keys = [key for key, value in entries]
                self.assertEqual(len(keys), len(set(keys)))
                self.assertEqual(set(keys), set(ids))
                self.assertTrue(all(isinstance(value, str) and value.strip() for key, value in entries))

        class Article(HTMLParser):
            def __init__(self):
                super().__init__(); self.article = False; self.tag = None; self.text = ""; self.items = []
            def handle_starttag(self, tag, attrs):
                if tag == "article": self.article = True
                elif self.article and tag in ("h1", "h2", "p"): self.tag, self.text = tag, ""
            def handle_data(self, text):
                if self.tag: self.text += text
            def handle_endtag(self, tag):
                if tag == self.tag: self.items.append([tag, self.text]); self.tag = None
                if tag == "article": self.article = False
        article = Article()
        article.feed(Path("api/public_content/understanding_the_record.html").read_text(encoding="utf-8"))
        self.assertEqual(article.items, [entry[1:] for entry in source])
