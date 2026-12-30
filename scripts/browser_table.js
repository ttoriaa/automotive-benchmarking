// Read only the public specification cells of the currently rendered parameter page.
function readParameterTable() {
  const match = location.pathname.match(/^\/auto\/params-carIds-x-(\d+)\/?$/);
  if (!match) throw Error("请先登录并打开车系参数页");
  const rows = Array.from(document.querySelectorAll('div[class*="table_row__"]'));
  const header = rows.find(row => row.querySelector("h1"));
  if (!header) throw Error("参数表尚未加载");
  const models = Array.from(header.querySelectorAll("h1"), h => h.innerText.trim());
  const expected = header.innerText.match(/共\s*(\d+)\s*款车型/);
  if (!expected || Number(expected[1]) !== models.length ||
      models.some(name => !name) || new Set(models).size !== models.length) {
    throw Error("车型列数或名称异常");
  }
  const labels = new Set(["官方指导价", "能源类型", "纯电续航里程(km)工信部",
    "纯电续航里程(km)CLTC", "高压快充平台", "充电时间", "快充电量(%)",
    "电池类型", "电芯品牌", "电池容量(kWh)", "电池能量密度(Wh/kg)"]);
  const fields = {};
  for (const row of rows) {
    const [label, ...cells] = Array.from(row.children);
    const key = label?.innerText.trim();
    if (!labels.has(key)) continue;
    const lines = cells[0]?.className.includes("table_is-nest__")
      ? Array.from(cells[0].children, line => Array.from(line.children)) : [cells];
    if (!lines.length || lines.some(line => line.length !== models.length)) {
      throw Error(key + "列数与车型不符");
    }
    const values = models.map((_, i) => lines.map(line =>
      line[i].innerText.replace(/[●○]/g, "").trim().replace(/\n+/g, " / ")
    ).filter(Boolean).join(" / "));
    if (fields[key] && JSON.stringify(fields[key]) !== JSON.stringify(values)) {
      throw Error(key + "重复且数值不一致");
    }
    fields[key] = values;
  }
  return {series: match[1], models, fields};
}
