import type { Metadata } from "next";
import Link from "@/components/shared/link";
import { JsonLd } from "@/components/shared/json-ld";
import { PageHeader } from "@/components/shared/page-header";
import type { Lang } from "@/lib/i18n";
import { asLang, sectionCopy, sectionMetadata } from "@/lib/seo/copy";
import { aboutPageJsonLd } from "@/lib/seo/json-ld";
import { SITE_URL } from "@/lib/seo/site";
import { uiSectionTitle } from "@/lib/ui/classes";

// Plain words on what Sipply is, so readers, search engines and AI assistants can say it in one line
// (and don't confuse it with other products called Sipply)
export const revalidate = 86400;

type Props = { params: Promise<{ lang: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return sectionMetadata("about", "/about", asLang((await params).lang));
}

type Section = { title: string; body: React.ReactNode };

const REPO = "https://github.com/fanyang-888/Sipply-Artificial-Intelligence-news-aggregator";

function sections(lang: Lang): Section[] {
  const link = (href: string, text: string) => (
    <Link href={href} className="no-underline underline-offset-4 [color:var(--accent)] hover:underline">
      {text}
    </Link>
  );
  const code = (text: string) => <code className="font-mono text-[0.9em] text-foreground">{text}</code>;
  if (lang === "zh") {
    return [
      {
        title: "Sipply 是什么",
        body: (
          <>
            Sipply（sipply.dev）是一个每日 AI 新闻摘要网站。它把 AI 公司、科技媒体和研究论文的报道收集起来，同一件事的多篇报道归成一个“故事”，按重要程度排序，每个故事配一段摘要、几条要点、它为什么重要，以及全部原文链接。
          </>
        ),
      },
      {
        title: "给谁看",
        body: "想每天花几分钟跟上 AI 行业的人：产品经理、开发者，以及在学 AI 或找相关工作的学生。每个故事都写了对这三类读者分别意味着什么。",
      },
      {
        title: "多久更新",
        body: "每天更新 4 次（北京时间 10 点、16 点、22 点和凌晨 4 点）。每个故事页都标着最后更新时间。",
      },
      {
        title: "中英双语",
        body: (
          <>
            每个页面都有英文版和简体中文版，中文版在 {code("/zh")} 下。原文多为英文，摘要和译文由 AI 模型生成，每个故事都附原文链接，方便核对。
          </>
        ),
      },
      {
        title: "消息来源",
        body: "TechCrunch、The Verge、Ars Technica、The Register、VentureBeat 等科技媒体；OpenAI、Google DeepMind、Anthropic、Hugging Face 的官方博客；arXiv 上的 AI 论文；以及 Import AI 等行业简报。",
      },
      {
        title: "还能看什么",
        body: (
          <>
            {link("/radar", "趋势雷达")}：Hacker News、Bluesky、YouTube、GitHub 和新闻里正在讨论的 AI 话题。
            {link("/archive", "资料库")}：全部故事，可搜索。{link("/topics", "公司与模型")}、{link("/weekly", "每周回顾")}和{link("/daily", "按日浏览")}。
          </>
        ),
      },
      {
        title: "其他订阅方式",
        body: (
          <>
            首页可以订阅每日邮件；也可以用 {link("/feed.xml", "RSS")}。在 Claude 等 AI 助手里添加自定义连接器，地址填 {code(`${SITE_URL}/mcp`)}，就能直接问 Sipply 今天的新闻。
          </>
        ),
      },
      {
        title: "谁做的",
        body: <>Sipply 是 Fan Yang 的独立个人项目，不隶属于任何新闻机构，代码公开在 {link(REPO, "GitHub")}。</>,
      },
    ];
  }
  return [
    {
      title: "What Sipply is",
      body: "Sipply (sipply.dev) is a daily AI news digest. It collects reporting from AI labs, the tech press and research papers, groups the articles about the same event into one story, ranks the stories by how big the news is, and gives each a short summary, key takeaways, why it matters, and links to every source.",
    },
    {
      title: "Who it is for",
      body: "Anyone who wants to keep up with the AI industry in a few minutes a day: product managers, developers, and students learning AI or looking for work in it. Each story says what it means for each of those readers.",
    },
    {
      title: "How often it updates",
      body: "Four times a day, at 02:00, 08:00, 14:00 and 20:00 UTC. Every story page shows when it was last updated.",
    },
    {
      title: "English and Chinese",
      body: (
        <>
          Every page is in English and in Simplified Chinese, under {code("/zh")}. Summaries and translations are written by AI models, and every story links its original articles so you can check them.
        </>
      ),
    },
    {
      title: "Sources",
      body: "Tech press such as TechCrunch, The Verge, Ars Technica, The Register and VentureBeat; the official blogs of OpenAI, Google DeepMind, Anthropic and Hugging Face; AI papers on arXiv; and newsletters such as Import AI.",
    },
    {
      title: "What else is here",
      body: (
        <>
          The {link("/radar", "Trend Radar")}: AI topics people are discussing on Hacker News, Bluesky, YouTube, GitHub and in the news. The {link("/archive", "archive")} of every story, searchable; pages for {link("/topics", "companies and models")}, {link("/weekly", "weekly recaps")} and {link("/daily", "AI news by day")}.
        </>
      ),
    },
    {
      title: "Other ways to follow",
      body: (
        <>
          A daily email (sign up on the home page) and an {link("/feed.xml", "RSS feed")}. In Claude or another AI assistant, add a custom connector with the URL {code(`${SITE_URL}/mcp`)} and ask Sipply for today&apos;s news.
        </>
      ),
    },
    {
      title: "Who makes it",
      body: <>Sipply is an independent personal project by Fan Yang, not part of any news organization. Its code is public on {link(REPO, "GitHub")}.</>,
    },
  ];
}

export default async function AboutPage({ params }: Props) {
  const lang = asLang((await params).lang);
  const copy = sectionCopy("about", lang);
  return (
    <>
      <JsonLd data={aboutPageJsonLd({ name: copy.title, description: copy.description, path: "/about", lang })} />
      <PageHeader title={copy.title} description={copy.description} />
      <div className="max-w-2xl space-y-10 pb-16">
        {sections(lang).map((s) => (
          <section key={s.title}>
            <h2 className={uiSectionTitle}>{s.title}</h2>
            <p className="text-[16px] leading-relaxed [color:var(--text-soft)]">{s.body}</p>
          </section>
        ))}
      </div>
    </>
  );
}
