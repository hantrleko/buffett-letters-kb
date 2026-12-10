# 翻译完成报告（2026-12-04）

## 完成范围

本轮新增 **1,671** 个非 table 段落。每块均按年份顺序导入并运行 `validate.py`，每封结束后运行 `export ... 1 9999 --missing`，只剩 table 段。表中分母包含 table；非 table 段落均已完成。

| 信件 | 已译／总段数 | table段数 | 本轮新增 |
|---|---:|---:|---:|
| bh-1982 | 119／123 | 4 | 18 |
| bh-1983 | 128／133 | 5 | 128 |
| bh-1984 | 144／150 | 6 | 144 |
| bh-1985 | 170／174 | 4 | 170 |
| bh-1986 | 149／154 | 5 | 149 |
| bh-1988 | 191／195 | 4 | 191 |
| bh-1989 | 203／207 | 4 | 203 |
| bh-1990 | 244／252 | 8 | 244 |
| bh-1991 | 124／131 | 7 | 124 |
| bh-1992 | 154／161 | 7 | 154 |
| bh-1993 | 146／152 | 6 | 146 |
| 合计 | 1,772／1,832 | 60 | 1,671 |

英文原文、glossary、pipeline脚本及本轮开始前的译文没有修改；没有调用外部翻译服务，没有 commit 或 push。翻译块保存在 `pipeline/chunks/`，正文导入到 `content/letters/zh/`。

## 最终校验

最后一次 `pipeline/.venv/Scripts/python.exe pipeline/validate.py` 输出：

```text
VALIDATION PASSED: 48 English letters checked; 1565 warnings (1565 glossary, 0 length)
```

- length错误及警告均为0；1,565条glossary警告不阻塞校验，其中包含已有译文警告及语境、指代、固定搭配造成的匹配提示。例如`bh-1992-p079`把price/book value ratio译为“市净率”，不是漏译账面价值。
- 本轮固定公司名及会计术语已统一，受影响的块均重新导入、逐块校验。
- 首次导入1983年首块时，`bh-1983-p018`曾因重复附入帕斯卡引文的英文，出现1.08的长度比例错误；改用通行中文引文后重新校验通过，未降低门槛。
- 最终只读核对通过：61个保护文件未改变，7,000个本轮之前的中文段落未改变；1,671个新段落与chunk一致、原文换行一致，无缺失正文、无新增table译文。
- 最后一次`npm run build`退出码为0。Astro检查32个文件，0 errors、0 warnings、0 hints；静态站点及Pagefind构建通过。Vite仍提示部分压缩后资源超过500 kB，这是非阻塞提示，本轮未修改前端脚本。
- 本轮未运行交互式浏览器测试；任务是内容翻译，站点已通过实际构建。

## 建议人工复核的段落

以下是专名、双关、引文、源文异常或专业术语的复核清单，不代表存在遗漏。

- `bh-1982-p115`：合并纳税扩大慈善捐赠基数的说法，译为“可用于捐赠的计税基数”，可进一步核对税务用语。
- `bh-1982-p121`：Associated Retail Stores采用“联合零售商店公司”，建议确认是否已有统一中文名称。
- `bh-1983-p027`：保留“家族留有10%股权”和“向年轻经理人授予10%股权期权”两个独立安排，没有推定期权已经行使。
- `bh-1983-p030`：歌德引文采用直译并附英文，建议核对既定引文译法。
- `bh-1983-p093`：约吉·贝拉的重复措辞刻意译为“又要再来一次似曾相识了”，以保留幽默。
- `bh-1983-p099`：结构化赔付及损失准备金交易不在开始时确认利润，译法需结合保险会计理解。
- `bh-1983-p108`：阿斯特夫人的“400人”指社交圈，译文保留这一历史典故。
- `bh-1984-p023`：源文为Robert Wesco，译“罗伯特·韦斯科”；可能涉及Robert Vesco的拼写错误，未擅改原名。
- `bh-1984-p033`：此处Tom Murphy关联通用汽车，与本信末尾的大都会通信经理人不能混为同一人。
- `bh-1984-p150`：此处Tom Murphy关联大都会通信，中文依glossary使用“汤姆·墨菲”。
- `bh-1984-p075`：structured settlements采用“结构化和解”，与其他年份“结构化赔付”的用语可进一步统一。
- `bh-1984-p076`：loss reserve assumptions采用“损失准备金承接”，建议核对专业译名。
- `bh-1985-p036`：Comte译“孔德”，引文直译并保留英文。
- `bh-1985-p066`：Rip Van Winkle为虚构人物，译“瑞普·凡·温克尔”。
- `bh-1985-p081`：布卢姆金家族几个人名只有昵称，按原文音译，没有擅补全名。
- `bh-1985-p151`：Childcraft暂译《儿童天地》，建议核对既定书名。
- `bh-1986-p143`：General Utilities Doctrine采用“通用公用事业原则”，保留英文，建议核对税法判例的标准中文名称。
- `bh-1986-p147`：“伽利略模式”指改口撤回旧观点，保留典故。
- `bh-1986-p154`：原文类型为p但内容是孤立表格尾行，只译“净利润”，金额及排列保留，没有猜测单位。
- `bh-1988-p009`：“七圣昂首进场”保留圣徒进场的意象，没有直接采用歌曲名。
- `bh-1988-p023`：源文将偿债能力称为“第三个问题”，但前文列为第二个；译文保留源文次序。
- `bh-1988-p077`：戈德温把“苦与甜”说成“苦与酸”的口误，译为“苦的酸的一起受”并附英文。
- `bh-1988-p121`：保留电影《富贵逼人》的“身在其中”双关及国家机构供饭的监狱暗示。
- `bh-1988-p139`：贝拉的重复措辞译为“似曾相识的感觉又来了一遍”，附英文。
- `bh-1988-p144`：保留《绿野仙踪》台词及多萝西、托托人名。
- `bh-1989-p142`：promoters/promotees双关采用“交易发起人／被忽悠人士”。
- `bh-1989-p160`：LIFO inventory cushion译为“采用后进先出法形成的可观存货缓冲”。
- `bh-1989-p166`：institutional imperative采用“机构惯性”，建议统一术语。
- `bh-1989-p189`：K&W Products采用“K＆W产品公司”，保留字母专名并意译通名，没有采用缺乏依据的“凯达”。
- `bh-1990-p046`：counterrevelation采用“反向顿悟”，保留英文自造词。
- `bh-1990-p050`：继续使用“反向顿悟”，呼应p046。
- `bh-1990-p097`：保留“胖女士尚未唱歌”典故及漱口的夸张说法。
- `bh-1990-p130`：琼斯镇饮料死亡事件典故中，Kool-Aid采用“酷爱”。
- `bh-1990-p131`：financiopath采用“金融反社会人格”，附英文。
- `bh-1990-p133`：星期英文名称都含y的双关无法完全中文化，保留英文线索。
- `bh-1990-p184`：讽刺文章中的事务所名称采用音译，建议复核其戏拟意味。
- `bh-1990-p192`：沿用同一戏拟事务所译名。
- `bh-1990-p226`：Stated Value采用“设定价值”，建议核对优先股术语。
- `bh-1991-p052`：源文税率为`7%-8«%`，上限疑有乱码；保留为“7%—8«%”并注明异常，没有猜改为8½%。
- `bh-1991-p054`：源文内容虽呈表格形式，类型却为p，依任务要求完整翻译并保持单段。
- `bh-1991-p094`：the real thing兼有可口可乐广告双关，译“正宗之选”并保留英文说明。
- `bh-1991-p096`：Mistake Du Jour译“今日特供：错误”，保留菜单式幽默。
- `bh-1992-p021`：源文Santyana疑为Santayana拼写遗漏，保留原英文并译“桑塔亚纳”。
- `bh-1992-p022`：croaked兼有蛙叫与死亡双关，译文保留两层意思。
- `bh-1992-p039`：爱丽丝“今天也有果酱”引文采用直译并保留英文。
- `bh-1992-p098`：competitive tontine译为竞争版“最后幸存者独得财产的互助赌局”。
- `bh-1992-p134`：dogma/karma押韵双关采用“教条被命数碾过去”，保留英文。
- `bh-1993-p019`：保留以Shoe Business替换Show Business的歌曲谐趣及英文。
- `bh-1993-p041`：表格提取形成的非table残句只翻译现有内容，没有与p042合并。
- `bh-1993-p050`：漫画虚构人物名采用音译，未确认可靠通行译名。
- `bh-1993-p094`：原文只写Justice Stewart，译“斯图尔特大法官”，没有擅补名字。

## 本轮glossary未收录的公司、机构、人名及采用译名

以下按信件列出，便于核对同一封信内部的译名。不同年份中的译名变体也如实保留；本轮没有修改glossary。已收录的通用汽车、查理·芒格等不重复列入。各信末尾Warren E. Buffett统一为“沃伦·E.巴菲特”（部分译文用中文间隔点）。

### bh-1982

公司：Associated Retail Stores＝联合零售商店公司；Diversified Retailing Company＝多元化零售公司（沿用该信此前译法）。

人名：Joan Atherton＝琼·阿瑟顿；Mike Goldberg＝迈克·戈德堡（沿用此前译法）；Gladys Kaiser＝格拉迪斯·凯泽；Verne McKenzie＝弗恩·麦肯齐；Bill Scott＝比尔·斯科特；Phil Liesche＝菲尔·利舍；Ben Rosner＝本·罗斯纳；Jack Ringwalt＝杰克·林沃尔特。

### bh-1983

公司／机构：American Furniture Mart＝美国家具市场；Sanka＝山卡咖啡；Audit Bureau of Circulations＝发行量审计局；Courier-Express＝信使快报；Buffalo Evening News, Inc.＝布法罗晚间新闻公司（法律实体名）；National Fire and Marine Insurance Company＝国民火灾与海上保险公司；Continental Divide Insurance＝大陆分水岭保险公司；Exxon＝埃克森；Mobil＝美孚；Texaco＝德士古；Citicorp＝花旗集团；Bank America＝美国银行；Chase Manhattan＝大通曼哈顿银行；Manufacturers Hanover＝汉诺威制造商银行；J. P. Morgan＝J.P.摩根。

人名：Pascal＝帕斯卡；Louie Blumkin＝路易·布卢姆金；Goethe＝歌德；Keynes＝凯恩斯；Louie Vincenti＝路易·文森蒂；Alfred Kirchhofer＝阿尔弗雷德·基尔霍费尔；Murray Light＝默里·莱特；Stan Lipsey＝斯坦·利普西；Henry Urban＝亨利·厄本；Chuck Huggins＝查克·哈金斯；Yogi Berra＝约吉·贝拉；Mike Goldberg＝迈克·戈德堡；Roland Miller＝罗兰·米勒；Tom Rowley＝汤姆·罗利；Don Wurster＝唐·沃斯特；Jack Byrne＝杰克·伯恩；Bill Snyder＝比尔·斯奈德；Mrs. Astor＝阿斯特夫人；Adam Smith＝亚当·斯密。

### bh-1984

公司／机构：Peat, Marwick, Mitchell & Co.／Peat Marwick＝毕马威米切尔会计师事务所／毕马威；General Foods＝通用食品公司；Exxon＝埃克森公司；Citicorp＝花旗集团；New York University／NYU＝纽约大学；Levitz Furniture／Levitz＝莱维茨家具公司／莱维茨；Courier-Express＝信使快报；Best's＝贝氏；Columbia Insurance Company＝哥伦比亚保险公司；Washington Public Power Supply System／WPPSS＝华盛顿公共电力供应系统；Bonneville Power Administration＝邦纳维尔电力管理局；Consolidated Edison＝联合爱迪生公司；Diversified Retailing Company, Inc.／DRC＝多元零售公司；American Broadcasting Companies, Inc.＝美国广播公司。

人名／家族：Robert Wesco＝罗伯特·韦斯科；Blumkin family＝布卢姆金家族；Clifton Garvin, Jr.＝小克利夫顿·加文；Walter Wriston＝沃尔特·里斯顿；Frank Cary＝弗兰克·卡里；Paul Volcker＝保罗·沃尔克；Louie＝路易；Ron＝罗恩；Irv＝欧文；Steve＝史蒂夫；Ben Franklin＝本杰明·富兰克林；Horatio Alger＝霍雷肖·阿尔杰；Chuck Huggins／Chuck＝查克·哈金斯／查克；Stan Lipsey＝斯坦·利普西；Alfred Kirchhofer＝阿尔弗雷德·基尔希霍费尔；Murray Light＝默里·莱特；Mike Goldberg＝迈克·戈德堡；Jack Byrne／Jack＝杰克·伯恩／杰克；Bill Snyder／Bill＝比尔·斯奈德／比尔；Phil Graham＝菲尔·格雷厄姆；Billy Rose＝比利·罗斯；Charlie Brown＝查理·布朗；John Loomis＝约翰·卢米斯；Dan Burke＝丹·伯克。

### bh-1985

公司／品牌：Fireman's Fund＝消防员基金保险公司；General Foods＝通用食品公司；Philip Morris＝菲利普莫里斯公司；Waumbec Mills＝万贝克纺织厂；Burlington Industries＝伯灵顿工业公司；Chrysler＝克莱斯勒；Best's＝贝氏；Except-For Insurance Company＝要不是保险公司（戏拟名称）；Wesco-Financial Insurance Company＝韦斯科金融保险公司；Beatrice Companies＝比阿特丽斯公司；Washington Public Power Supply System＝华盛顿公共电力供应系统；American Broadcasting Companies＝美国广播公司；Campbell Hausfeld＝坎贝尔豪斯菲尔德；Wayne＝韦恩；The Illinois National Bank and Trust Company＝伊利诺伊国民银行及信托公司；Rockford Bancorp Inc.＝罗克福德银行控股公司。

人名／虚构人物：St. Peter＝圣彼得；Al Capone＝阿尔·卡彭；Jim Ferguson＝吉姆·弗格森；Phil Smith＝菲尔·史密斯；Ken Chace＝肯·蔡斯；Garry Morrison＝加里·莫里森；Adam Smith＝亚当·斯密；Karl Marx＝卡尔·马克思；Comte＝孔德；Woody Allen＝伍迪·艾伦；Samuel Johnson＝塞缪尔·约翰逊；Rip Van Winkle＝瑞普·凡·温克尔；Chuck Huggins＝查克·哈金斯；Stan Lipsey＝斯坦·利普西；Louie＝路易；Ron＝罗恩；Irv＝欧文；Steve＝史蒂夫；Patrick Henry＝帕特里克·亨利；Pogo＝波哥；Mark Twain＝马克·吐温；Mike Goldberg＝迈克·戈德堡；Jack Byrne＝杰克·伯恩；Bill Snyder＝比尔·斯奈德；Kay Graham＝凯·格雷厄姆；Dan Burke＝丹·伯克；Ralph Schey＝拉尔夫·谢伊；Lester Maddox＝莱斯特·马多克斯。

产品／书名：Childcraft＝《儿童天地》；Cherry Coke＝樱桃可口可乐。

### bh-1986

公司／机构：Ogilvy & Mather＝奥美广告公司；SF Financial Group＝斯科特·费泽金融集团；Courier-Express＝信使快报；Fireman's Fund＝消防员基金保险公司；Allstate＝好事达保险；State Farm＝州立农业保险；Washington Public Power Supply System＝华盛顿公共电力供应系统；Lear-Siegler＝利尔·西格勒；Unilever＝联合利华；Chesebrough-Ponds＝切斯布鲁·旁氏；NHP, Inc.＝全国住房合伙公司；Weyerhauser＝惠好公司（英文沿用原文拼写）；Salvation Army＝救世军。

人名／家族：Blumkins＝布卢姆金家族；Heldmans＝赫尔德曼家族；Mike Goldberg＝迈克·戈德堡；Chuck Huggins＝查克·哈金斯；Stan Lipsey＝斯坦·利普西；Ralph Schey＝拉尔夫·谢伊；Jack Nicklaus＝杰克·尼克劳斯；Arnold Palmer＝阿诺德·帕尔默；David Ogilvy＝大卫·奥格威；Murray Light＝默里·莱特；Bob Heldman＝鲍勃·赫尔德曼；Warren Heldman＝沃伦·赫尔德曼；George Heldman＝乔治·赫尔德曼；Gary／Roger／Fred＝加里／罗杰／弗雷德；Woody Allen＝伍迪·艾伦；Bill Snyder＝比尔·斯奈德；Mae West＝梅·韦斯特；President Johnson＝约翰逊总统；Edgar Kaiser＝埃德加·凯泽；Rod Heller＝罗德·赫勒；Galileo＝伽利略；Ben Franklin＝本杰明·富兰克林。

### bh-1988

公司／机构：Scott Fetzer Manufacturing Group＝斯科特·费泽制造集团；Mutual Savings and Loan＝互助储蓄贷款协会；Scott Fetzer Financial＝斯科特·费泽金融公司；Precision Steel Warehouse＝精密钢材仓储公司；Dillard's＝迪拉德百货；Omaha World-Herald＝奥马哈世界先驱报；Campbell Hausfeld＝坎贝尔·豪斯菲尔德公司；Kellogg＝家乐氏；General Mills＝通用磨坊；Fireman's Fund＝消防员基金保险公司；Texaco＝德士古；Washington Public Power Supply Systems／WPPSS＝华盛顿公共电力供应系统；Standard & Poor's＝标准普尔；Royal Dutch＝荷兰皇家石油；Graham-Newman Corp.＝格雷厄姆—纽曼公司；Rockwood & Co.＝洛克伍德；Schroeder Trust＝施罗德信托公司；Arcata Corp.＝阿卡塔公司；Kohlberg, Kravis, Roberts & Co.／KKR＝科尔伯格—克拉维斯—罗伯茨公司；RJR Nabisco＝雷诺兹—纳贝斯克公司；First Boston＝第一波士顿；Henderson Brothers, Inc.＝亨德森兄弟公司；The Cleveland Clinic＝克利夫兰诊所；Ohio University＝俄亥俄大学；Case Western Reserve＝凯斯西储大学；Columbia University＝哥伦比亚大学。

人名：Dave Hillstrom＝戴夫·希尔斯特罗姆；William Dillard＝威廉·迪拉德；Louie／Ron／Irv＝路易／罗恩／欧文；Stan Lipsey＝斯坦·利普西；Murray Light＝默里·莱特；Chuck Huggins＝查克·哈金斯；Heldman＝赫尔德曼；Bob／George／Gary／Roger／Fred＝鲍勃／乔治／加里／罗杰／弗雷德；Ralph Kiner＝拉尔夫·基纳；Steve Trout／Dizzy Trout＝史蒂夫·特劳特／迪齐·特劳特；Ralph Schey＝拉尔夫·谢伊；Rebecca Friedman＝丽贝卡·弗里德曼；Louis＝路易斯；Ike Friedman＝艾克·弗里德曼；Alan＝艾伦；Marvin Cohn＝马文·科恩；Donald Yale＝唐纳德·耶尔；Sam Goldwyn＝萨姆·戈德温；Mike Goldberg＝迈克·戈德堡；Dinos Iordanou＝迪诺斯·约尔达努；Dan Burke＝丹·伯克；Bill Snyder＝比尔·斯奈德；Kay Graham＝凯·格雷厄姆；Dick Simmons＝迪克·西蒙斯；Peter Lynch＝彼得·林奇；Mae West＝梅·韦斯特；John Gutfreund＝约翰·古特弗罗因德；Jay Pritzker＝杰伊·普利兹克；Peter Sellers＝彼得·塞勒斯；Ivan Boesky＝伊万·博斯基；Yogi Berra＝约吉·贝拉；Dorothy／Toto＝多萝西／托托；Herb Stein＝赫布·斯坦；William Thomas Henderson＝威廉·托马斯·亨德森；Jim Maguire＝吉姆·马奎尔；David L. Dodd／Dave Dodd＝戴维·L.多德／戴夫·多德；Keynes＝约翰·梅纳德·凯恩斯。

### bh-1989

公司／机构：Scott Fetzer Financial Group＝斯科特·费泽金融集团；Mutual Savings & Loan＝互助储蓄贷款协会；Scott Fetzer Manufacturing Group＝斯科特·费泽制造集团；U. S. League of Savings Institutions＝美国储蓄机构联盟；Bishop's Lodge＝主教山庄；Hal Riney & Partners, Inc.＝哈尔·赖尼与合伙人公司；Courier-Express＝信使快报；Sun Newspaper of Omaha＝奥马哈太阳报；Maytag＝美泰克；Fireman's Fund＝消防员基金保险公司；Buffett & Son＝巴菲特父子杂货店；Washington Public Power Supply Systems＝华盛顿公共电力供应系统；USAir Group, Inc.＝全美航空集团；Champion International Corp.＝冠军国际公司；Loews＝洛斯集团；Motorola＝摩托罗拉；FSLIC＝联邦储蓄贷款保险公司；Hochschild Kohn＝霍克希尔德·科恩百货；Diversified Retailing＝多元零售公司；Dempster Mill Manufacturing＝登普斯特制造公司；K&W Products＝K＆W产品公司；Henderson Brothers, Inc.＝亨德森兄弟公司；Orpheum Theatre＝奥菲姆剧院；Red Lion Hotel＝红狮酒店；Radisson-Redick Tower＝拉迪森—雷迪克塔酒店；Marriott＝万豪酒店。

人名／家族：Carl Sagan＝卡尔·萨根；Rip Van Winkle＝瑞普·凡·温克尔；Blumkin＝布卢姆金；Friedman＝弗里德曼；Heldman＝赫尔德曼；Chuck Huggins＝查克·哈金斯；Stan Lipsey＝斯坦·利普西；Ralph Schey＝拉尔夫·谢伊；Miller Huggins＝米勒·哈金斯；Ike Friedman＝艾克·弗里德曼；Roz＝罗兹；Alan＝艾伦；Warren＝沃伦；Marvin Cohn＝马文·科恩；Don Yale＝唐·耶尔；Hal Riney＝哈尔·赖尼；Horatio Alger＝霍雷肖·阿尔杰；Louie＝路易；Ron＝罗恩；Irv Blumkin＝欧文·布卢姆金；Murray Light＝默里·莱特；Bob／George／Gary／Roger／Fred＝鲍勃／乔治／加里／罗杰／弗雷德；Adam Smith＝亚当·斯密；Mike Goldberg＝迈克·戈德堡；Rod Eldred＝罗德·埃尔德雷德；Dinos Iordanou＝迪诺斯·约尔达努；Phil Urban＝菲尔·厄本；Don Wurster＝唐·沃斯特；Roberto Goizueta＝罗伯托·戈伊苏埃塔；Don Keough＝唐·基奥；Ray DeVoe＝雷·德沃；John Gutfreund＝约翰·古特弗罗因德；Colman Mockler, Jr.＝小科尔曼·莫克勒；Ed Colodny＝埃德·科洛德尼；Andy Sigler＝安迪·西格勒；Scarlett O'Hara＝斯嘉丽·奥哈拉；Ken Galbraith＝肯·加尔布雷思；Peter Pan＝彼得·潘；Jesse Unruh＝杰西·昂鲁；Jackie Mason＝杰基·梅森；Robert Benchley＝罗伯特·本奇利；Mae West＝梅·韦斯特；Samuel Goldwyn＝塞缪尔·戈德温；Harry Bottle＝哈里·博特尔；Jim Maguire＝吉姆·马奎尔；St. Augustine＝圣奥古斯丁。

### bh-1990

公司／机构：Scott Fetzer Financial Group＝斯科特·费泽金融集团；Scott Fetzer Manufacturing＝斯科特·费泽制造集团；Mutual Savings & Loan／Mutual Savings＝互助储蓄贷款公司；Tiffany's＝蒂芙尼；Wal-Mart＝沃尔玛；Levitz＝莱维茨；Circuit City Stores＝电路城；Campbell Hausfeld＝坎贝尔·豪斯菲尔德；RJR Nabisco＝雷诺兹纳贝斯克；Washington Public Power Supply System＝华盛顿公共电力供应系统；USAir Group, Inc.／USAir＝全美航空集团／全美航空；Champion International Corp.＝冠军国际公司；Piedmont＝皮德蒙特航空；The United Way＝联合劝募协会；Orpheum Theater＝奥菲姆剧院；Radisson-Redick Tower＝丽笙雷迪克塔酒店；Red Lion Hotel＝红狮酒店；Marriott＝万豪酒店；U. S. Steel Corporation＝美国钢铁公司；Price, Bacon, Guthrie & Colpitts＝普赖斯、培根、格思里与科尔皮茨事务所。

人名／家族：Emily＝艾米莉；Beemer the Clown＝小丑比默；Blumkins＝布卢姆金家族；Friedman family＝弗里德曼家族；Heldmans＝赫尔德曼家族；Mike Goldberg＝迈克·戈德堡；Chuck Huggins＝查克·哈金斯；Stan Lipsey＝斯坦·利普西；Ralph Schey＝拉尔夫·谢伊；Ike Friedman＝艾克·弗里德曼；Alan＝艾伦；Marvin Cohn＝马文·科恩；Donald Yale＝唐纳德·耶尔；Roz＝罗兹；Janis＝贾妮丝；Susie＝苏茜；Rebecca＝丽贝卡；Louie Blumkin＝路易·布卢姆金；Fran Blumkin＝弗兰·布卢姆金；Irv＝欧文；Ron＝罗恩；Ann Filkins＝安·菲尔金斯；George Heldman＝乔治·赫尔德曼；Bob／Fred／Gary／Roger＝鲍勃／弗雷德／加里／罗杰；Rod Eldred＝罗德·埃尔德雷德；Dinos Iordanou＝迪诺斯·约尔达努；Don Wurster＝唐·沃斯特；Carl Reichardt＝卡尔·赖夏特；Paul Hazen＝保罗·黑曾；Dan Burke＝丹·伯克；Thomas J. Watson Sr.＝老托马斯·J.沃森；Bertrand Russell＝伯特兰·罗素；Woody Allen＝伍迪·艾伦；Ed Colodny＝埃德·科洛德尼；Seth Schofield＝塞思·斯科菲尔德；Colman Mockler, Jr.＝小科尔曼·莫克勒；Ken Chace＝肯·蔡斯；Susan＝苏珊；Nicholas Kenner＝尼古拉斯·肯纳；Myron C. Taylor＝迈伦·C.泰勒。

### bh-1991

公司／机构：H.H. Brown＝H·H·布朗公司；Scott Fetzer Financial Group＝斯科特·费泽金融集团；Mutual Savings & Loan＝互助储蓄贷款协会；Melville Shoe／Melville Corp.＝梅尔维尔鞋业／梅尔维尔公司；Brown Shoe＝布朗鞋业；USAir＝全美航空；Champion／Champion International＝冠军国际；Guinness＝健力士；Xerox＝施乐；Wal-Mart＝沃尔玛；Federal National Mortgage Association／Fannie Mae＝联邦国民抵押贷款协会／房利美；RJR Nabisco＝雷诺兹纳贝斯克；First Empire State Corp.＝第一帝国州公司；ACF Industries＝美国车辆与铸造工业公司；Midway＝中途航空；Pan Am＝泛美航空；America West＝美国西部航空；Continental＝大陆航空；TWA＝环球航空；The United Way＝联合劝募协会；Berkshire Fine Spinning Associates＝伯克希尔精纺联合公司；Hathaway Manufacturing Co.＝哈撒韦制造公司；Orpheum Theater＝奥菲姆剧院；Radisson-Redick Tower＝丽笙雷迪克塔酒店；Red Lion Hotel＝红狮酒店；Marriott＝万豪酒店；Patek Philippe＝百达翡丽；Disney World＝迪士尼世界。

人名／家族：Blumkins＝布卢姆金一家；Friedman family＝弗里德曼一家；Heldmans＝赫尔德曼一家；Mike Goldberg＝迈克·戈德堡；Chuck Huggins＝查克·哈金斯；Stan Lipsey＝斯坦·利普西；Ralph Schey＝拉尔夫·谢伊；Frank Rooney＝弗兰克·鲁尼；George Mira＝乔治·米拉；Andy Gustafson＝安迪·古斯塔夫森；Brad Sherman＝布拉德·舍曼；Julia Child＝朱莉娅·蔡尔德；Ray Heffernan＝雷·赫弗南；Frances Heffernan＝弗朗西丝·赫弗南；John Loomis＝约翰·卢米斯；Jackie Mason＝杰基·梅森；Rip Van Winkle＝瑞普·凡·温克尔；John Maynard Keynes＝约翰·梅纳德·凯恩斯；F. C. Scott＝F·C·斯科特；David Maxwell＝戴维·麦克斯韦；Bob Wilmers＝鲍勃·威尔默斯；Seth Schofield＝塞思·斯科菲尔德；Malcolm G. Chace, Jr.＝小马尔科姆·G·蔡斯；Malcolm III＝马尔科姆三世；Kim＝金；Gladys Kaiser＝格拉迪斯·凯泽；Nicholas Kenner＝尼古拉斯·肯纳；Queen Victoria＝维多利亚女王；Pope Pius IX＝教皇庇护九世；Rudyard Kipling＝鲁德亚德·吉卜林；Madame Curie＝居里夫人；Albert Einstein＝阿尔伯特·爱因斯坦。

### bh-1992

公司／机构：Munger, Tolles & Olson＝芒格、托尔斯与奥尔森律师事务所；Central States Indemnity＝中部各州保险公司；H. H. Brown＝H.H.布朗鞋业；Lowell Shoe Company＝洛厄尔鞋业公司；Scott Fetzer Financial Group＝斯科特·费泽金融集团；Mutual Savings & Loan＝互助储蓄贷款协会；The Weather Channel＝天气频道；State Farm＝州立农业保险公司；Guinness＝健力士；General Dynamics＝通用动力公司；ACF Industries／ACF＝美国车辆铸造工业公司；WPPSS＝华盛顿公共电力供应系统；RJR Nabisco＝雷诺兹纳贝斯克；Chrysler Financial＝克莱斯勒金融；Texaco＝德士古；Time-Warner＝时代华纳；USAir＝全美航空；British Airways＝英国航空；Council of Institutional Investors＝机构投资者协会；Wal-Mart＝沃尔玛；Nucor＝纽柯钢铁；Dover＝多佛集团；Golden West Financial＝金西金融；Price Co.＝普莱斯公司；The United Way＝联合劝募协会；Orpheum Theater＝奥菲姆剧院；Radisson-Redick Tower＝丽笙雷迪克塔酒店；Red Lion Hotel＝红狮酒店；Marriott＝万豪酒店。品牌Nursemates＝护士伴侣。

人名：Deryck Maughan＝德里克·莫恩；Bob Denham＝鲍勃·登汉姆；Don Howard＝唐·霍华德；John Macfarlane＝约翰·麦克法兰；Ron Olson＝罗恩·奥尔森；Santyana＝桑塔亚纳；Bill Kizer＝比尔·凯泽；Bill／Dick／John（凯泽之子）＝比尔／迪克／约翰；Jack Ringwalt＝杰克·林沃尔特；Frank Rooney＝弗兰克·鲁尼；Alice（文学人物）＝爱丽丝；Don Wurster＝唐·沃斯特；Rod Eldred＝罗德·埃尔德雷德；Bill Anders＝比尔·安德斯；Orville＝奥维尔·莱特；John Burr Williams＝约翰·伯尔·威廉姆斯；Seth Schofield＝塞思·斯科菲尔德；Abraham Lincoln＝亚伯拉罕·林肯；Gladys Kaiser＝格拉迪斯·凯泽；Verne McKenzie＝弗恩·麦肯齐；Marc Hamburg＝马克·汉伯格；Ralph Schey＝拉尔夫·谢伊；Professor Parkinson＝帕金森教授；Jim Maguire＝吉姆·马奎尔。

### bh-1993

公司／机构：H. H. Brown＝H.H.布朗鞋业；Lowell Shoe＝洛厄尔鞋业；Nordstrom＝诺德斯特龙；J.C. Penney＝杰西潘尼；Wrigley＝箭牌；Hershey Foods＝好时食品；Dow Jones＝道琼斯公司；American Heart Association＝美国心脏协会；American Cancer Society＝美国癌症协会；The United Way＝联合劝募协会；Melville Corp.＝梅尔维尔公司；Radisson-Redick Tower＝丽笙雷迪克塔酒店；Red Lion Hotel＝红狮酒店；Marriott＝万豪酒店；Omaha Royals＝奥马哈皇家队；Nashville Sounds＝纳什维尔之声队。

人名／家族／虚构人物：Frank Rooney＝弗兰克·鲁尼（后称弗兰克）；Jim Issler＝吉姆·伊斯勒；Harold Alfond＝哈罗德·阿尔方德（后称哈罗德）；Peter Lunder＝彼得·伦德（后称彼得）；Li'l Abner／Abner＝小阿布纳／阿布纳；Appassionatta Van Climax＝阿帕西奥娜塔·范·克莱马克斯（后称阿帕西奥娜塔）；Old Man Mose／Mose＝莫斯老头／莫斯；Rod Eldred＝罗德·埃尔德雷德；Brad Kinstler＝布拉德·金斯特勒；Kizer family＝凯泽家族；Don Wurster＝唐·沃斯特；Justice Stewart＝斯图尔特大法官；Peter Lynch＝彼得·林奇；Mae West＝梅·韦斯特；Susie＝苏茜；Howard＝霍华德；Katharine Graham／Kay＝凯瑟琳·格雷厄姆／凯；Don Keough＝唐·基奥（后称唐）；Roberto Goizueta＝罗伯托·戈伊苏埃塔；Mrs. See＝喜诗夫人；Susan Jacques＝苏珊·雅克（后称苏珊）；Michael Jordan＝迈克尔·乔丹。

其他专名：Fortune＝《财富》（多封信）；Orpheum Theater＝奥菲姆剧院；Rosenblatt Stadium＝罗森布拉特球场；The Indefensible＝无可辩解号。
