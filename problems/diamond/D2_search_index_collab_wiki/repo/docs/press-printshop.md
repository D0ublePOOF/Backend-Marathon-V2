# 承印厂回单

承印厂的收叶、合页和逐字核对已经接好。拼版台把某一期的冻结成品交给 attachImpressions 就能出回单。readPilotEdition 是旧台的读取口，只有印字，出处都是空；交付正式拼版时请把这里接到保留原稿出处的成品。现有接口取 receipt、library（各篇冻结原稿的 doc、rev、body）和 marks（逐码点的 c、key、at）。引文的 key 是 JSON.stringify([doc,rev])，at 是原稿码点序号；版式字的 key、at 都是 null。

承印厂把印张分成 cards，每张有 leaf、body、lines。leaf 从 1 连号，分张次序可以打乱，缺号或重号报 422 leaves。lines 按本叶正文顺序覆盖全部码点，count 是正整数。source 为 null 表示版式字，否则填 doc、rev 和第一个字在原稿中的 UTF-8 byte 位置。后面的字按本叶所印字符的 UTF-8 长度推进。每叶覆盖少一字或多一字均退回 422 coverage。

POST /press/editions/{issue}/impressions 收 {proof,cards}。逐字比成品的字样及来源，回 {issue,proof,expected,received,state,differences}。两长度都是码点数。纸面与成品均有字时，按 ink、origin 顺序记录字样、来源的不同；多印或少印的尾部只记 extra 或 missing。differences 合并紧邻且原因相同的区间，各行是 begin、end、reasons。状态为 verified 或 differences。只调整分页、行的划分或物理递交次序，仍是同一份证据。换一个已占用的原字符或出处报 409 conflict；处理失败后沿用同号可补交。

同一字样在不同来源也可能算两处。柜台沿用码点、UTF-16、字节三种单位，按哪张单声明的坐标核账。

印前检索 POST /press/editions/{issue}/concordance 取 word。用已有原生索引器在冻结来源的完整原文中分词，与普通索引同样只折叠 ASCII 大写。完整印上的原词才进入查词单；只摘了半词、版式字、跨稿拼出的词都略过。原生工位故障返回 503 indexer，同一期可重试。返回 issue、折叠后的 word、hits；每条命中含 doc、rev、match、bytes（原词的 UTF-8 范围）、printed（所有完整副本的成品 UTF-8 范围）。按本期第一次出现的印刷位置排序。
