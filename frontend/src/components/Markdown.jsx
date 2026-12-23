import { marked } from "marked";
import DOMPurify from "dompurify";
export default function Markdown({ children, className = "" }) {
  const html = DOMPurify.sanitize(marked.parse(children || ""));
  return <div className={`markdown-body ${className}`} dangerouslySetInnerHTML={{ __html: html }} />;
}
