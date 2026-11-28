"""Markdown builder fixes for doctree nodes used by the Godot documentation."""

from sphinx_markdown_builder.contexts import (
    SubContext,
    SubContextParams,
    TableContext,
    WrappedContext,
)
from sphinx_markdown_builder.translator import MarkdownTranslator, pushing_context
from docutils import nodes
from tabulate import tabulate


class HeaderlessTableContext(TableContext):
    """Keep every body row when a table has no explicit ``thead``."""

    def make(self):
        ctx = SubContext()
        prefix = self.internal_context.make()
        if prefix:
            ctx.add(prefix)

        if self.headers:
            headers = self.make_row(self.headers[0])
            body = list(map(self.make_row, [*self.headers[1:], *self.body]))
        elif self.body:
            body = list(map(self.make_row, self.body))
            headers = [""] * len(self.body[0])
        else:
            return ctx.make()

        ctx.add(tabulate(body, headers=headers, tablefmt="github"), prefix_eol=2)
        return ctx.make()


class GodotMarkdownTranslator(MarkdownTranslator):
    """Translate Godot-specific nodes without dropping their children."""

    @pushing_context
    def visit_tip(self, _node):
        self._push_box("TIP")

    @pushing_context
    def visit_danger(self, _node):
        self._push_box("DANGER")

    @pushing_context
    def visit_caution(self, _node):
        self._push_box("CAUTION")

    # These nodes are wrappers whose children already have Markdown handlers.
    def visit_abbreviation(self, _node):
        pass

    def depart_abbreviation(self, _node):
        pass

    def visit_desc_optional(self, _node):
        pass

    def depart_desc_optional(self, _node):
        pass

    @pushing_context
    def visit_caption(self, _node):
        self._push_context(WrappedContext("*", params=SubContextParams(2, 2)))

    @pushing_context
    def visit_centered(self, _node):
        self._push_context(SubContext(SubContextParams(2, 2)))

    def visit_video_node(self, node):
        sources = node.get("sources", [])
        src = sources[0][0] if sources else ""
        label = node.get("alt") or node.get("caption") or "video"
        self.add(f"[Video: {label}]({src})", prefix_eol=2, suffix_eol=2)
        raise nodes.SkipNode

    def visit_meta(self, _node):
        raise nodes.SkipNode

    @pushing_context
    def visit_table(self, _node):
        self._push_context(HeaderlessTableContext(params=SubContextParams(2, 1)))

    def visit_image(self, node):
        uri = node["uri"]
        alt = node.attributes.get("alt", "")
        self.add(f"![{alt}]({uri})")


def setup(app):
    app.set_translator("markdown", GodotMarkdownTranslator, override=True)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
