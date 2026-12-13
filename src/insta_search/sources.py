from insta_search.graph_source import GraphCreatorsSource, GraphHashtagSource
from insta_search.serper_source import SerperSource


def finder_sources(hashtags=(), creators=False):
    chosen = [SerperSource()]
    if hashtags:
        chosen.append(GraphHashtagSource(hashtags))
    if creators:
        chosen.append(GraphCreatorsSource())
    return chosen
