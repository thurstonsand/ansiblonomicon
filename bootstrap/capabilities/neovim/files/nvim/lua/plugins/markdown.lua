return {
  -- Biome owns Markdown: its LSP reports diagnostics, and it formats wherever a biome.json
  -- applies, so this drops the lang.markdown extra's markdownlint-cli2 linter, formatter and Mason install.
  {
    "mfussenegger/nvim-lint",
    optional = true,
    opts = function(_, opts)
      opts.linters_by_ft.markdown = nil
    end,
  },
  {
    "stevearc/conform.nvim",
    optional = true,
    opts = function(_, opts)
      -- biome-check requires a biome.json; Prettier formats Markdown everywhere else.
      local function formatters(bufnr)
        local biome = require("conform").get_formatter_info("biome-check", bufnr).available
        return { biome and "biome-check" or "prettier", "markdown-toc" }
      end
      for _, ft in ipairs({ "markdown", "markdown.mdx" }) do
        opts.formatters_by_ft[ft] = formatters
      end
    end,
  },
  {
    "mason-org/mason.nvim",
    opts = function(_, opts)
      opts.ensure_installed = vim.tbl_filter(function(tool)
        return tool ~= "markdownlint-cli2"
      end, opts.ensure_installed)
    end,
  },
  {
    "neovim/nvim-lspconfig",
    opts = function(_, opts)
      local marksman = opts.servers and opts.servers.marksman
      if not marksman or marksman.enabled == false then
        return
      end

      marksman.root_dir = function(bufnr, on_dir)
        local name = vim.api.nvim_buf_get_name(bufnr)

        -- Marksman crashes on Diffview's Git object paths, so only attach to real files.
        if name == "" or not vim.uv.fs_stat(name) then
          return
        end

        local root_markers = vim.lsp.config.marksman.root_markers or { ".marksman.toml", ".git" }
        on_dir(vim.fs.root(name, root_markers) or vim.fs.dirname(name))
      end
    end,
  },
  {
    "MeanderingProgrammer/render-markdown.nvim",
    opts = { pipe_table = { enabled = false } },
  },
  {
    "ice345/markdown-table-wrap.nvim",
    ft = { "markdown" },
    opts = {
      preview_mode = "inline",
      max_width_ratio = 0.9,
      min_col_width = 8,
      max_col_width = 50,
    },
  },
  {
    "HakonHarnes/img-clip.nvim",
    ft = { "markdown" },
    cmd = { "PasteImage", "ImgClipConfig", "ImgClipDebug" },
    keys = {
      {
        "<leader>mi",
        function()
          require("img-clip").paste_image()
        end,
        desc = "Paste Image",
        mode = { "n" },
      },
    },
    cond = function()
      return vim.fn.has("win32") == 1
        or vim.fn.executable("pngpaste") == 1
        or vim.fn.executable("wl-paste") == 1
        or vim.fn.executable("xclip") == 1
    end,
    opts = {
      default = {
        dir_path = "images",
        relative_to_current_file = true,
        use_absolute_path = false,
        embed_image_as_base64 = false,
        prompt_for_file_name = true,
        drag_and_drop = {
          insert_mode = true,
        },
      },
      filetypes = {
        markdown = {
          template = "![$CURSOR]($FILE_PATH)",
          download_images = false,
        },
      },
    },
  },
}
