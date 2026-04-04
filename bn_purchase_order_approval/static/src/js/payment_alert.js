/** @odoo-module **/

import { ListController } from "@web/views/list/list_controller";
import { registry } from '@web/core/registry';
import { listView } from "@web/views/list/list_view";
import { useService } from "@web/core/utils/hooks";

class AccountMoveBillToastController extends ListController {
    setup() {
        super.setup();
        this.notification = useService("notification");
        this.checkForAlerts();
    }

    onMounted() {
        this._onLoad = this.model.on("load", this.checkForAlerts.bind(this));
    }

    onWillUnmount() {
        if (this._onLoad) {
            this._onLoad();
        }
    }

    async checkForAlerts() {
        // Only show notification once per view session
        if (this.hasShownNotification) return;
        
        try {
            // Fetch all vendor bills that need attention
            const bills = await this.model.orm.searchRead(
                'account.move',
                [
                    ['move_type', '=', 'in_invoice'], 
                    ['show_payment_alert', '=', true]
                ],
                ['name'],
                { context: this.model.context }
            );
            
            if (bills.length > 0) {
                // Format bill names for display
                const billNames = bills.map(bill => bill.name);
                let message;
                
                if (bills.length === 1) {
                    message = `Vendor Bill "${billNames[0]}" requires your attention.`;
                } else if (bills.length <= 10) {
                    const last = billNames.pop();
                    message = `Vendor Bills ${billNames.map(name => `"${name}"`).join(', ')} and "${last}" require your attention.`;
                } else {
                    const billNames = bills.map(bill => `"${bill.name}"`).join(', ');

                    // For more than 10 bills, show a summary
                    message = `${bills.length} vendor bills require your attention, including: ${billNames}`;
                }
                
                this.notification.add(message, {
                    type: "info",
                    sticky: true,  // Keep visible until dismissed
                });
            }
        } catch (error) {
            console.error("Error while checking for alerts:", error);
        }
    }
}

export const AccountMoveListView = {
    ...listView,
    Controller: AccountMoveBillToastController,
};

registry.category("views").add("account_move_tree_toast", AccountMoveListView);