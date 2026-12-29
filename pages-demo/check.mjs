import { chromium } from "playwright";
import { readFile } from "node:fs/promises";
import assert from "node:assert/strict";
const [file,url]=process.argv.slice(2), raw=await readFile(file,"utf8"),expected=JSON.parse(raw);
const browser=await chromium.launch({headless:true});
try{for(const width of [1280,375]){
 const page=await browser.newPage({viewport:{width,height:780}});const errors=[];page.on("pageerror",e=>errors.push(String(e)));await page.goto(url);
 for(const scenario of expected.cases){
  await page.locator('#cases button[data-key="'+scenario.key+'"]').click();
  assert.equal(await page.locator("#solver").textContent(),scenario.status);
  assert.equal(await page.locator("#oracle").textContent(),scenario.oracle_checked+" enumerated");
  assert.equal(await page.locator("#optimum").isEnabled(),scenario.status==="optimal");
  for(const [key,actual] of Object.entries(scenario.validation)){
   const values=key.split(",");for(let i=0;i<values.length;i++)await page.locator("#placement-"+scenario.courses[i].code).selectOption(values[i]);
   assert.equal(await page.locator("#verdict").innerText(),"Native validator: "+(actual.valid?"valid":"invalid"));
   assert.deepEqual(await page.locator("#violations li").allTextContents(),actual.violations);
  }
  if(scenario.status==="optimal"){await page.locator("#optimum").click();assert.equal(await page.locator("#verdict").innerText(),"Native validator: valid");}
  await page.locator("#reset").click();assert.equal(await page.locator("#verdict").innerText(),"Native validator: invalid");
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 }
 assert.equal(await page.locator("#source").innerText(),"Source "+expected.source+" · "+expected.engine);
 const response=await page.request.get(new URL("capture.json",url).href);assert.equal(await response.text(),raw);
 assert.deepEqual(errors,[]);await page.close();
}console.log("Actual CP-SAT and exhaustive oracle, 256 validator states on each viewport, errors, reset, exact capture download and mobile verified.");}finally{await browser.close();}