document.addEventListener('DOMContentLoaded', async () => {
    const chatBox = document.getElementById('chatBox');
    const userInput = document.getElementById('userInput');
    const sendBtn = document.getElementById('sendBtn');
    const typingIndicator = document.getElementById('typingIndicator');
    const ticketPopup = document.getElementById('ticketPopup');
    const ticketDetails = document.getElementById('ticketDetails');
    const viewTicketBtn = document.getElementById('viewTicketBtn');
    const closeTicketBtn = document.getElementById('closeTicketBtn');
    const customerHeader = document.getElementById('customerHeader');
    const customerName = document.getElementById('customerName');
    const customerProducts = document.getElementById('customerProducts');
    const warrantyStatus = document.getElementById('warrantyStatus');
    const logoutBtn = document.getElementById('logoutBtn');
    const welcomeMessage = document.getElementById('welcomeMessage');
    
    let currentCustomer = null;

    // Load customer profile on page load
 // In script.js, update the loadCustomerProfile function
    const loadCustomerProfile = async () => {
        try {
            const response = await fetch('/customer/profile');
            if (response.ok) {
                currentCustomer = await response.json();
                displayCustomerInfo(currentCustomer);
                
                const isNewCustomer = currentCustomer.is_new_customer === true;
                
                if (isNewCustomer) {
                    welcomeMessage.innerHTML = `
                        Hi ${currentCustomer.name}! Welcome to Volkswagen support. What can I help you with today?
                    `;
                } else {
                    welcomeMessage.textContent = `Hi ${currentCustomer.name}! Good to see you again. What do you need help with?`;
                }
            } else {
                window.location.href = '/';
            }
        } catch (error) {
            console.error('Error loading customer profile:', error);
            window.location.href = '/';
        }
    };

    const clearNewCustomerFlag = async () => {
        try {
            // This would call an endpoint to clear the new customer flag
            // For now, we'll just update the local state
            if (currentCustomer) {
                currentCustomer.is_new_customer = false;
            }
        } catch (error) {
            console.error('Error clearing new customer flag:', error);
        }
    };

    const displayCustomerInfo = (customer) => {
        customerHeader.style.display = 'flex';
        customerName.textContent = customer.name;
        customerProducts.textContent = customer.vehicles?.length || 0;
        
        // Check warranty status
        const activeWarranties = customer.vehicles?.filter(p => new Date(p.warranty_end) > new Date()).length || 0;
        warrantyStatus.textContent = `${activeWarranties} Active`;
        warrantyStatus.style.color = activeWarranties > 0 ? '#28a745' : '#dc3545';
        
        // Show new badge only for actual new customers
        if (customer.is_new_customer === true) {
            const newBadge = document.createElement('span');
            newBadge.textContent = ' 🆕 New';
            newBadge.style.background = '#ffc107';
            newBadge.style.color = 'black';
            newBadge.style.padding = '2px 6px';
            newBadge.style.borderRadius = '10px';
            newBadge.style.fontSize = '0.7rem';
            newBadge.style.marginLeft = '5px';
            customerName.parentNode.appendChild(newBadge);
        }
    };

    const logout = async () => {
        try {
            await fetch('/logout', { method: 'POST' });
            window.location.href = '/';
        } catch (error) {
            console.error('Logout error:', error);
        }
    };

    // ... (rest of your existing chat functions remain the same)
    const addMessage = (text, sender, metadata = {}) => {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message', `${sender}-message`);
        
        // Check if text contains HTML or should be treated as plain text
        if (text.includes('<br>') || text.includes('<strong>')) {
            messageElement.innerHTML = text;
        } else {
            messageElement.textContent = text;
        }

        // Add badges for AI messages with metadata
        if (sender === 'ai' && metadata) {
            const badgesContainer = document.createElement('div');
            badgesContainer.classList.add('message-badges');

            if (metadata.sentiment) {
                const sentimentBadge = document.createElement('span');
                sentimentBadge.classList.add('badge', `sentiment-${metadata.sentiment}`);
                sentimentBadge.textContent = `Sentiment: ${metadata.sentiment}`;
                badgesContainer.appendChild(sentimentBadge);
            }

            if (metadata.intent) {
                const intentBadge = document.createElement('span');
                intentBadge.classList.add('badge', 'intent-badge');
                intentBadge.textContent = `Intent: ${metadata.intent}`;
                badgesContainer.appendChild(intentBadge);
            }

            if (metadata.priority) {
                const priorityBadge = document.createElement('span');
                priorityBadge.classList.add('badge', 'priority-badge');
                priorityBadge.textContent = `Priority: ${metadata.priority}`;
                badgesContainer.appendChild(priorityBadge);
            }

            if (metadata.escalation_level) {
                const escalationBadge = document.createElement('span');
                escalationBadge.classList.add('badge', 'escalation-badge');
                escalationBadge.textContent = `Escalation: ${metadata.escalation_level}`;
                badgesContainer.appendChild(escalationBadge);
            }

            if (badgesContainer.children.length > 0) {
                messageElement.appendChild(badgesContainer);
            }

            // Add knowledge base panel if available
            if (metadata.knowledge_base) {
                const knowledgePanel = document.createElement('div');
                knowledgePanel.classList.add('knowledge-panel');
                
                const knowledgeTitle = document.createElement('div');
                knowledgeTitle.classList.add('knowledge-title');
                knowledgeTitle.textContent = '📚 Knowledge Base Reference';
                
                const knowledgeContent = document.createElement('div');
                knowledgeContent.textContent = metadata.knowledge_base;
                
                knowledgePanel.appendChild(knowledgeTitle);
                knowledgePanel.appendChild(knowledgeContent);
                messageElement.appendChild(knowledgePanel);
            }
        }

        chatBox.appendChild(messageElement);
        chatBox.scrollTop = chatBox.scrollHeight;
    };

    const showTypingIndicator = () => {
        typingIndicator.style.display = 'block';
        chatBox.scrollTop = chatBox.scrollHeight;
    };

    const hideTypingIndicator = () => {
        typingIndicator.style.display = 'none';
    };

    const showTicketPopup = (ticketData) => {
        ticketDetails.innerHTML = `
            <div class="ticket-detail"><strong>ID:</strong> ${ticketData.ticket_id}</div>
            <div class="ticket-detail"><strong>Status:</strong> ${ticketData.status}</div>
            <div class="ticket-detail"><strong>Priority:</strong> ${ticketData.priority}</div>
            <div class="ticket-detail"><strong>Agent:</strong> ${ticketData.assigned_agent}</div>
        `;
        ticketPopup.style.display = 'block';
        
        // Store ticket ID for the view button
        viewTicketBtn.dataset.ticketId = ticketData.ticket_id;
    };

    const handleSend = async () => {
        const messageText = userInput.value.trim();
        if (!messageText) return;

        addMessage(messageText, 'user');
        userInput.value = '';
        userInput.disabled = true;
        sendBtn.disabled = true;

        showTypingIndicator();

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message: messageText }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            
            // Simulate typing delay for better UX
            setTimeout(() => {
                hideTypingIndicator();
                addMessage(data.response_text, 'ai', {
                    sentiment: data.sentiment,
                    intent: data.intent,
                    priority: data.priority,
                    escalation_level: data.escalation_level,
                    knowledge_base: data.knowledge_base_reference
                });

                // Show ticket popup if a ticket was created
                if (data.ticket_created) {
                    showTicketPopup(data.ticket_data);
                }
            }, 1000);

        } catch (error) {
            hideTypingIndicator();
            console.error('Error fetching AI response:', error);
            addMessage("Sorry, I'm having trouble connecting. Please try again later.", 'ai');
        } finally {
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
        }
    };

    // Event Listeners
    sendBtn.addEventListener('click', handleSend);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            handleSend();
        }
    });

    closeTicketBtn.addEventListener('click', () => {
        ticketPopup.style.display = 'none';
    });

    viewTicketBtn.addEventListener('click', () => {
        const ticketId = viewTicketBtn.dataset.ticketId;
        window.open(`/dashboard?ticket=${ticketId}`, '_blank');
        ticketPopup.style.display = 'none';
    });

    logoutBtn.addEventListener('click', logout);

    // Initialize
    await loadCustomerProfile();
});