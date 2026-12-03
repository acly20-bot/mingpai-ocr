import test from 'node:test';
import assert from 'node:assert/strict';
import {extractSupplementSerials as extract, decideSupplementSerial as decide} from './merge.mjs';

test('exact Chinese/English labels and OCR-split labels', () => {
  assert.deepEqual(extract('型号：WZ-50C6\n出厂编号：\nWZ52190516\nREF: XA12345'), ['WZ52190516']);
  assert.deepEqual(extract('序列号：１２３０４５\n产品编号：ZX-30024\nS/N: 0O1234\nSerial No. A-200/25'), ['123045','ZX-30024','0O1234','A-200/25']);
  assert.deepEqual(extract('背面产品编号:621410090\nserial number: 621410090'), ['621410090']);
});
test('reads UDI serial only, stops at next field', () => {
  assert.deepEqual(extract('UDI: (01)06971234567891(21)S010116(11)241201(10)XY33'), ['S010116']);
  assert.deepEqual(extract('(01)06971234567891(10)LOT1234'), []);
  assert.deepEqual(extract('SN: A12345 REF: K7777\nS/N: A12345 MODEL: A100'), ['A12345']);
});
test('rejects unrelated codes and electrical/ambiguous input', () => {
  for (const s of ['型号：WZ-50C6\n出厂日期：2023-01-16\nREF: 654321','620150980\n220V~50Hz','SENSOR N6789','SN: 220V\n序列号: 100V-240V\n产品编号: 50/60Hz','SN:\nMODEL: 1234','序列号：2024-09-05','SN: 240 V','SN: 12345 67890','SN: REF-2121']) assert.deepEqual(extract(s),[],s);
});
test('does not truncate a serial at field-like suffixes or OCR artifacts', () => {
  assert.deepEqual(extract('SN: A12345LOT\nS/N: AB1234REF'), ['A12345LOT','AB1234REF']);
  assert.deepEqual(extract('(21)0217004hu|99970743\nSN\n0217004hul99970743'), ['0217004hul99970743']);
});
test('known field OCR samples keep only positive serial evidence', () => {
  assert.deepEqual(extract('REF\n1506-8600-000\nSN\nCBRZ40009\n(01)00840682102346(21)CBRZ40009(11)200520'), ['CBRZ40009']);
  assert.deepEqual(extract('型号、规格：SV600\nAA6-21014709\nSN\n2022-01-08\n(11)220108\n(21)AA6-21014709'), ['AA6-21014709']);
});
test('a unique explicit candidate fills a blank code', () => {
  assert.deepEqual(decide({raw:'REF: 123455\nSN: AA-88895',currentCode:'',model:'WZ-50C6'}),{action:'fill',code:'AA-88895',candidates:['AA-88895']});
  assert.deepEqual(decide({raw:'SN: WZ-50C6',currentCode:'',model:'WZ-50C6'}),{action:'fill',code:'WZ-50C6',candidates:['WZ-50C6']});
});
test('preserves a manually edited or different existing serial', () => {
  assert.deepEqual(decide({raw:'SN: AB1234',currentCode:'5555'}),{action:'conflict',code:'5555',candidates:['AB1234']});
  assert.equal(decide({raw:'SN: AB1234',currentCode:' WZ-50C6 ',model:'WZ-50C6',manualCode:true,currentCodeIsModelGuess:true}).action,'conflict');
  assert.equal(decide({raw:'SN: AB1234',currentCode:'',manualCode:true}).action,'conflict');
  assert.equal(decide({raw:'SN: AB1234',currentCode:'ab1234',manualCode:true}).action,'keep');
});
test('replaces a specifically marked model placeholder, not inferred/manual codes', () => {
  const a={raw:'出厂编号: SA0199',currentCode:'WZ50C6',model:'WZ-50C6'};
  assert.equal(decide(a).action,'conflict');
  assert.equal(decide({...a,currentCodeIsModelGuess:true}).code,'SA0199');
  assert.equal(decide({...a,currentCode:'WZ50C7',currentCodeIsModelGuess:true}).action,'conflict');
});
test('never picks between disagreeing positive serial labels', () => {
  assert.deepEqual(decide({raw:'SN: ABC123\n序列号：DEF456',currentCode:'ABC123'}),{action:'conflict',code:'ABC123',candidates:['ABC123','DEF456']});
});
