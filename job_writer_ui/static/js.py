"""
JavaScript code for interactive features.

This module contains custom JavaScript for adding copy buttons
to each chat message.
"""

CUSTOM_JS = """
(function() {
    'use strict';
    
    var processedIds = new Set();
    
    function addCopyButtons() {
        var messages = document.querySelectorAll('[data-testid="bot"], [data-testid="user"], .message-wrap');
        
        messages.forEach(function(messageEl) {
            var messageId = messageEl.getAttribute('data-testid') || messageEl.className || messageEl.id || messageEl.outerHTML.substring(0, 100);
            
            if (processedIds.has(messageId)) {
                return;
            }
            
            if (messageEl.querySelector('.copy-message-btn')) {
                processedIds.add(messageId);
                return;
            }
            
            var parentContainer = messageEl.closest('.message, .message-wrap, [class*="message"]');
            if (parentContainer && parentContainer.querySelector('.copy-message-btn')) {
                processedIds.add(messageId);
                return;
            }
            
            var messageContent = messageEl.querySelector('.markdown, .message-content, [data-testid="bot"] .markdown, [data-testid="user"] .markdown');
            if (!messageContent) {
                return;
            }
            
            // Only add copy button to bot messages (draft/final content), not user messages or system messages
            var isBotMessage = messageEl.hasAttribute('data-testid') && messageEl.getAttribute('data-testid') === 'bot';
            var isUserMessage = messageEl.hasAttribute('data-testid') && messageEl.getAttribute('data-testid') === 'user';
            
            // Skip if it's a user message or if message doesn't contain draft/final content
            if (isUserMessage) {
                return;
            }
            
            // Check if message contains draft/final content markers
            var messageText = messageContent.innerText || messageContent.textContent || '';
            var hasDraftContent = messageText.includes('**Draft**') || 
                                  messageText.includes('**Final Version**') || 
                                  messageText.includes('**Approved**') ||
                                  (isBotMessage && messageText.trim().length > 50);
            
            if (!hasDraftContent) {
                return;
            }
            
            var existingButtons = messageEl.querySelectorAll('button[title*="Copy"], button[title*="copy"], button[aria-label*="Copy" i], button[aria-label*="copy" i], .copy-message-btn');
            if (existingButtons.length > 0) {
                processedIds.add(messageId);
                return;
            }
            
            var parent = messageEl.parentElement;
            while (parent && parent !== document.body) {
                var parentButtons = parent.querySelectorAll('button[title*="Copy"], button[title*="copy"], button[aria-label*="Copy" i]');
                if (parentButtons.length > 0 && parent.classList.contains('message')) {
                    processedIds.add(messageId);
                    return;
                }
                parent = parent.parentElement;
            }
            
            var copyBtn = document.createElement('button');
            copyBtn.className = 'copy-message-btn';
            copyBtn.type = 'button';
            copyBtn.textContent = 'Copy';
            copyBtn.setAttribute('aria-label', 'Copy message content');
            
            copyBtn.onclick = function(e) {
                e.preventDefault();
                e.stopPropagation();
                
                var textToCopy = messageContent.innerText || messageContent.textContent || '';
                textToCopy = textToCopy.trim();
                
                if (!textToCopy) {
                    return;
                }
                
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(textToCopy).then(function() {
                        copyBtn.textContent = 'Copied!';
                        setTimeout(function() {
                            copyBtn.textContent = 'Copy';
                        }, 2000);
                    }).catch(function() {
                        fallbackCopy(textToCopy, copyBtn);
                    });
                } else {
                    fallbackCopy(textToCopy, copyBtn);
                }
            };
            
            var buttonWrapper = document.createElement('div');
            buttonWrapper.className = 'copy-btn-wrapper';
            buttonWrapper.style.cssText = 'position: absolute; bottom: 8px; right: 8px; z-index: 10; margin-left: 12px;';
            buttonWrapper.appendChild(copyBtn);
            
            // Add spacing wrapper around message content
            if (!messageContent.classList.contains('message-content-wrapper')) {
                messageContent.classList.add('message-content-wrapper');
                messageContent.style.paddingRight = '80px';
                messageContent.style.marginBottom = '8px';
            }
            
            var container = messageEl;
            if (window.getComputedStyle(container).position === 'static') {
                container.style.position = 'relative';
            }
            
            container.appendChild(buttonWrapper);
            processedIds.add(messageId);
        });
    }
    
    function fallbackCopy(text, btn) {
        var textArea = document.createElement('textarea');
        textArea.value = text;
        textArea.style.position = 'fixed';
        textArea.style.left = '-9999px';
        textArea.style.opacity = '0';
        document.body.appendChild(textArea);
        textArea.select();
        try {
            document.execCommand('copy');
            btn.textContent = 'Copied!';
        } catch (err) {
            btn.textContent = 'Copy failed';
        }
        document.body.removeChild(textArea);
        setTimeout(function() {
            btn.textContent = 'Copy';
        }, 2000);
    }
    
    function initCopyButtons() {
        addCopyButtons();
    }
    
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initCopyButtons);
    } else {
        initCopyButtons();
    }
    
    var observer = new MutationObserver(function(mutations) {
        var shouldUpdate = false;
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length > 0) {
                shouldUpdate = true;
            }
        });
        if (shouldUpdate) {
            setTimeout(addCopyButtons, 300);
        }
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
})();
"""
