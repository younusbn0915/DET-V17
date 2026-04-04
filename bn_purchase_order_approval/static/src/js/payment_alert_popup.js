odoo.define('bn_purchase_order_approval', function (require) {
    'use strict';

    const ListController = require('web.ListController');
    const viewRegistry = require('web.view_registry');
    const ListView = require('web.ListView');

    const AlertListController = ListController.extend({
        willStart: function () {
            return this._super.apply(this, arguments).then(() => {
                if (this.modelName === 'account.move') {
                    // This is where you'd fetch data to decide whether to show alert
                    const showAlert = this.model.localData;
                    const hasAlert = Object.values(showAlert).some(rec => rec.data.show_payment_alert);

                    if (hasAlert) {
                        this.displayNotification({
                            title: "Invoice Alert",
                            message: "Some invoices have passed half of their due period!",
                            type: 'warning'
                        });
                    }
                }
            });
        }
    });

    const AlertListView = ListView.extend({
        config: _.extend({}, ListView.prototype.config, {
            Controller: AlertListController,
        }),
    });

    viewRegistry.add('alert_list_view', AlertListView);
});
