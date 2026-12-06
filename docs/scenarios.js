const nodes = [
  ["question", "提出问题", "业务输入", 8, 49],
  ["keywords", "提取关键词", "识别查询意图", 23, 49],
  ["fields", "查字段", "Qdrant", 39, 22],
  ["metrics", "查指标", "Qdrant", 39, 49],
  ["values", "查字段取值", "Elasticsearch", 39, 76],
  ["sql", "生成 SQL", "合并表结构与取值", 57, 49],
  ["check", "预检 SQL", "EXPLAIN", 73, 49],
  ["repair", "重写 SQL", "带错误反馈", 73, 83],
  ["result", "返回结果", "执行与汇总", 91, 49],
];
const edges = [
  ["question","keywords"], ["keywords","fields"], ["keywords","metrics"], ["keywords","values"],
  ["fields","sql"], ["metrics","sql"], ["values","sql"], ["sql","check"],
  ["check","result"], ["check","repair",true], ["repair","result",true],
];
const orders = [
  ["A01","华北","paid",12000], ["A02","华北","paid",8500], ["A03","华北","refunded",6300],
  ["A04","华东","paid",9900], ["A05","华东","refunded",3200],
];
const scenarios = [
  ["华北已成交订单的销售总额是多少？","华北","paid","已成交","销售总额",true],
  ["华东退款订单有多少笔？","华东","refunded","退款","订单笔数",false],
].map(([title, region, status, statusLabel, metric, repair]) => {
  const amount = metric === "销售总额";
  const aggregate = amount ? "SUM(amount_cents)" : "COUNT(*)";
  const sql = `SELECT ${aggregate}\nFROM orders\nWHERE region = ? AND status = ?;`;
  const initial = repair ? sql.replace("amount_cents", "total_amount") : sql;
  const params = `参数：[${region}, ${status}]`;
  const rows = orders.filter(([,r,s]) => region === r && status === s);
  const value = amount ? `${(rows.reduce((sum,row)=>sum+row[3],0)/100).toFixed(2)} 元` : `${rows.length} 笔`;
  return {
    title,
    name: amount ? "区域销售额" : "区域退款笔数",
    context: amount ? "按地区与订单状态筛选，核对华北已成交订单的销售总额。" : "统计华东退款订单，核对筛选条件和命中的订单。",
    frames: [
      { id:"question", summary:"收到自然语言问题", input:title, output:"问题交给问数工作流。" },
      { id:"keywords", via:[["question","keywords"]], summary:"拆出地区、状态和统计要求", input:title, output:[region,statusLabel,metric].join(" · ") },
      { group:[
        { id:"fields", via:[["keywords","fields"]], summary:"匹配订单表中的字段", input:"地区、状态及统计要求", output:"orders.region、orders.status"+(amount ? "、orders.amount_cents" : "") },
        { id:"metrics", via:[["keywords","metrics"]], summary:"匹配指标「"+metric+"」", input:metric, output:aggregate+(amount ? "（查询结果以分计）" : "") },
        { id:"values", via:[["keywords","values"]], summary:"找到数据库中的取值", input:region+"、"+statusLabel, output:`region = ${region}\nstatus = ${status}` },
      ] },
      { id:"sql", via:[["fields","sql"],["metrics","sql"],["values","sql"]], summary:"合并上下文并生成首版 SQL", input:"订单表结构、统计口径、实际字段取值", output:initial, code:true, note:params },
      { id:"check", via:[["sql","check"]], summary:repair ? "预检发现字段不存在" : "预检通过，进入执行", input:"EXPLAIN 检查查询计划", output:repair ? "字段 total_amount 不存在，携带报错进入修正。" : "字段与查询结构通过检查。", warning:repair },
      ...(repair ? [{ id:"repair", via:[["check","repair"]], summary:"依据表结构改用正确的金额字段", input:"字段错误反馈 + orders 表结构", output:sql, code:true, note:params, warning:true }] : []),
      { id:"result", via:[[repair?"repair":"check","result"]], summary:"完成筛选和汇总", input:params, output:`在 ${orders.length} 条模拟订单中筛出 ${rows.length} 条，得到 ${value}。` },
    ],
    result:{
      value, description:`筛选条件为${region}、${statusLabel}。在 ${orders.length} 笔样本订单中命中 ${rows.length} 笔。`,
      facts: [["统计指标", metric], ["统计区域", region], ["命中订单", `${rows.length} 笔`]],
      sql, params,
      headers:["订单","地区","状态","金额"], rows:rows.map(([id,r,,cents])=>[id,r,statusLabel,`${(cents/100).toFixed(2)} 元`]),
    },
  };
});
