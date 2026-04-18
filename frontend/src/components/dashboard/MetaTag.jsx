import { Title, Meta, Link } from 'react-head';

export function MetaTag({
  title = 'Chakr Innovation | New Product Initiative',
  description = 'Smart Tender Management and Automation Platform by Chakr Innovation.',
  favicon = '/favicon.ico'
}) {
  return (
    <>
      <Title>{title}</Title>
      <Meta name="description" content={description} />
      <Link rel="icon" href={favicon} />
      <Meta property="og:title" content={title} />
      <Meta property="og:description" content={description} />
      <Meta property="og:image" content="/og-default.jpg" />
      <Meta property="og:type" content="website" />
      <Meta name="twitter:card" content="summary_large_image" />
      <Meta name="twitter:title" content={title} />
      <Meta name="twitter:description" content={description} />
    </>
  );
}
