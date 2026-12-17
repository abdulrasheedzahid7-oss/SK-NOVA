"""Fetch public metadata/abstracts from Wikimedia and arXiv APIs for a topic.
Only abstracts/summary text are collected; respect each item's reuse terms.
"""
import argparse, json, time
from pathlib import Path
import httpx
import xml.etree.ElementTree as ET

WIKI = "https://en.wikipedia.org/w/api.php"
ARXIV = "https://export.arxiv.org/api/query"
UA = "SK-AI-KnowledgeCollector/1.0 (educational research project)"

def collect_wikipedia(client, topic, limit):
    params = {"action":"query", "list":"search", "srsearch":topic, "srlimit":limit, "format":"json"}
    data = client.get(WIKI, params=params).json()
    results=[]
    for item in data.get("query",{}).get("search",[]):
        title=item["title"]
        page=client.get(WIKI, params={"action":"query","prop":"extracts","explaintext":1,"exintro":1,"titles":title,"format":"json"}).json()
        pages=page.get("query",{}).get("pages",{})
        for p in pages.values():
            text=p.get("extract","").strip()
            if text:
                results.append({"title":title,"content":text,"source_url":"https://en.wikipedia.org/?curid="+str(p.get("pageid")),"source_name":"Wikipedia","license_note":"Wikipedia text is generally CC BY-SA; verify attribution and share-alike obligations for reuse."})
    return results

def collect_arxiv(client, topic, limit):
    response=client.get(ARXIV, params={"search_query":"all:"+topic,"start":0,"max_results":limit,"sortBy":"relevance"})
    root=ET.fromstring(response.text)
    ns={"a":"http://www.w3.org/2005/Atom"}
    out=[]
    for entry in root.findall("a:entry",ns):
        title=" ".join((entry.findtext("a:title",default="",namespaces=ns)).split())
        summary=" ".join((entry.findtext("a:summary",default="",namespaces=ns)).split())
        link=entry.find("a:id",ns)
        if title and summary and link is not None:
            out.append({"title":title,"content":summary,"source_url":link.text,"source_name":"arXiv abstract","license_note":"Abstract metadata only; full-text reuse depends on the individual paper license. Verify before redistribution."})
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--topic",required=True)
    parser.add_argument("--limit",type=int,default=5)
    parser.add_argument("--output",default="training/online_knowledge.jsonl")
    args=parser.parse_args()
    if not 1 <= args.limit <= 20: parser.error("--limit must be between 1 and 20")
    headers={"User-Agent":UA}
    with httpx.Client(timeout=30,headers=headers,follow_redirects=True) as client:
        docs=collect_wikipedia(client,args.topic,args.limit)
        time.sleep(1)
        docs += collect_arxiv(client,args.topic,args.limit)
    path=Path(args.output); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",encoding="utf-8") as f:
        for doc in docs: f.write(json.dumps(doc,ensure_ascii=False)+"\n")
    print(f"Collected {len(docs)} records into {path}. Review source terms before reuse.")

if __name__=="__main__": main()
