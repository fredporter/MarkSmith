import {describe,expect,it} from "vitest";
import {bookSpread,panelRows,SAMPLE_PAGES} from "./teletextSpread";
import {moveItem,nextReady,SAMPLE_QUEUE} from "./mediaQueue";
describe("teletext spread",()=>{
 it("pairs book order, odd final blank right",()=>{
  expect(bookSpread(SAMPLE_PAGES,0).left?.id).toBe("p100");
  expect(bookSpread(SAMPLE_PAGES,1).right).toBeNull();
  expect(panelRows(null)).toHaveLength(25);
  expect(panelRows(SAMPLE_PAGES[0])[0]).toHaveLength(40);
 });
});
describe("media queue",()=>{
 it("moves and reports no ready placeholder",()=>{
  expect(moveItem(SAMPLE_QUEUE,"st-1",-1)[0].id).toBe("st-1");
  expect(nextReady(SAMPLE_QUEUE)).toBeNull();
 });
});
