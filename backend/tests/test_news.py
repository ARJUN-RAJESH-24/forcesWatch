import pytest
from app.news.crawler import clean_title, classify_news, GovtNewsCrawler
from app.models.news import NewsCategory


def test_clean_title():
    raw = "'VIMARSH' DRDO Meet \u2013 Raksha Mantri - PIB"
    cleaned = clean_title(raw)
    assert cleaned == "'VIMARSH' DRDO Meet - Raksha Mantri"

    raw2 = "New Navy Destroyer Commissioned - News On AIR"
    assert clean_title(raw2) == "New Navy Destroyer Commissioned"

    raw3 = "IAF Modernization Plans | DD News"
    assert clean_title(raw3) == "IAF Modernization Plans"


def test_classify_news():
    cat, is_critical = classify_news("DRDO successfully test-fires BrahMos supersonic cruise missile")
    assert cat == NewsCategory.DEFENCE.value
    assert is_critical is True

    # Ensure words like 'gains' do not falsely trigger 'ins'
    cat_gains, _ = classify_news("Sensex makes strong gains in morning trade")
    assert cat_gains == NewsCategory.NATIONAL.value

    # International news
    cat_intl, _ = classify_news("Jaishankar attends Quad Foreign Ministers summit")
    assert cat_intl == NewsCategory.INTERNATIONAL.value


@pytest.mark.anyio
async def test_news_retrieval():
    crawler = GovtNewsCrawler()
    articles = await crawler.get_recent_articles(category_filter="ALL", limit=5)
    assert len(articles) > 0
    first = articles[0]
    assert first.title
    assert first.source_name
    assert first.source_url.startswith("http")
