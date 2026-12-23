import React, { useState } from "react";
import {
  Plus,
  Search,
  MessageSquare,
  Pencil,
  Trash2,
  Check,
  X,
  PanelLeftClose,
  Settings,
  Sun,
  Moon,
} from "lucide-react";

export default function Sidebar({
  isOpen,
  onToggle,
  conversations,
  activeId,
  onSelect,
  onNewChat,
  onRename,
  onDelete,
  searchQuery,
  onSearchChange,
  theme,
  onToggleTheme,
  onOpenSettings,
}) {
  const [editingId, setEditingId] = useState(null);
  const [draftTitle, setDraftTitle] = useState("");

  const startRename = (conv, e) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setDraftTitle(conv.title);
  };

  const commitRename = (id, e) => {
    e?.stopPropagation();
    const trimmed = draftTitle.trim();
    if (trimmed) {
      onRename(id, trimmed);
    }
    setEditingId(null);
  };

  const cancelRename = (e) => {
    e?.stopPropagation();
    setEditingId(null);
  };

  const filtered = conversations;

  return (
    <aside className={`sidebar ${isOpen ? "open" : "collapsed"}`}>
      <div className="sidebar-header">
        <button className="btn-new-chat" onClick={onNewChat} title="New chat">
          <Plus size={16} />
          <span>New chat</span>
        </button>
        <button
          className="icon-btn"
          onClick={onToggle}
          aria-label="Collapse sidebar"
          title="Collapse sidebar"
        >
          <PanelLeftClose size={18} />
        </button>
      </div>

      <div className="sidebar-search">
        <Search size={14} className="search-icon" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search conversations..."
          aria-label="Search conversations"
        />
      </div>

      <div className="sidebar-list" role="list">
        {filtered.length === 0 ? (
          <div className="sidebar-empty">
            {searchQuery ? "No matching chats" : "No conversations yet"}
          </div>
        ) : (
          filtered.map((conv) => {
            const isActive = conv.id === activeId;
            const isEditing = conv.id === editingId;

            return (
              <div
                key={conv.id}
                role="listitem"
                className={`sidebar-item ${isActive ? "active" : ""}`}
                onClick={() => !isEditing && onSelect(conv.id)}
              >
                <MessageSquare size={15} className="item-icon" />

                {isEditing ? (
                  <div
                    className="rename-box"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <input
                      autoFocus
                      value={draftTitle}
                      onChange={(e) => setDraftTitle(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") commitRename(conv.id);
                        if (e.key === "Escape") cancelRename();
                      }}
                    />
                    <button
                      className="icon-btn-sm"
                      onClick={(e) => commitRename(conv.id, e)}
                      aria-label="Save title"
                    >
                      <Check size={14} />
                    </button>
                    <button
                      className="icon-btn-sm"
                      onClick={cancelRename}
                      aria-label="Cancel rename"
                    >
                      <X size={14} />
                    </button>
                  </div>
                ) : (
                  <>
                    <span className="item-title" title={conv.title}>
                      {conv.title}
                    </span>
                    <div className="item-actions">
                      <button
                        className="icon-btn-sm"
                        onClick={(e) => startRename(conv, e)}
                        aria-label="Rename conversation"
                        title="Rename"
                      >
                        <Pencil size={13} />
                      </button>
                      <button
                        className="icon-btn-sm danger"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDelete(conv.id);
                        }}
                        aria-label="Delete conversation"
                        title="Delete"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </>
                )}
              </div>
            );
          })
        )}
      </div>

      <div className="sidebar-footer">
        <button className="footer-btn" onClick={onToggleTheme}>
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          <span>{theme === "dark" ? "Light theme" : "Dark theme"}</span>
        </button>
        <button className="footer-btn" onClick={onOpenSettings}>
          <Settings size={16} />
          <span>Settings</span>
        </button>
      </div>
    </aside>
  );
}
