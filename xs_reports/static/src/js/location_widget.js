/** @odoo-module */

import { FileInput } from "@ivg_crm/core/file_input";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

import { Component } from "@odoo/owl";

export class LocationDocumentWidget extends Component {
    setup() {
        this.http = useService("http");
        this.notification = useService("notification");
        
        this.fileInput = document.createElement("input");
        this.fileInput.type = "file";
        this.fileInput.accept = "*";
        this.fileInput.multiple = true;
        this.location = (null, null);
        this.lat = '';
        this.long = '';
        this.errorCode = null;
        this.fileInput.onchange = this.onInputChange.bind(this);
        var self = this;
        $(".o_widget_attach_document_location button").attr(
            'style', 'color:red;'
        );
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
                self.showPosition.bind(self)
            );
        }
        else{
            alert('Please allow gps');
        }
    }
    showPosition(position) {
        console.log(position.coords.latitude);
        this.lat = position.coords.latitude;
        this.long = position.coords.longitude;
        $(".o_widget_attach_document_location button").attr(
            'style', 'display: block;'
        );
        $("#location_msg").attr(
            'style', 'display: none;'
            );
            console.log(position.coords.latitude);
        

    }
    async onInputChange() {
        console.log(this.long);
        const fileData = await this.http.post(
            "/web/binary/upload_attachment_location",
            {
                csrf_token: odoo.csrf_token,
                ufile: [...this.fileInput.files],
                model: this.props.record.resModel,
                id: this.props.record.resId,
                lat: this.lat,
                long: this.long,
            },
            "text"
        );
        const parsedFileData = JSON.parse(fileData);
        if (parsedFileData.error) {
            throw new Error(parsedFileData.error);
        }
        await this.onFileUploaded(parsedFileData);
    }

    async triggerUpload() {
        console.log('trigger upload');
        console.log(navigator.geolocation);
 
        if (await this.beforeOpen()) {
            this.fileInput.click();
        }
    }

    async onFileUploaded(files) {
        console.log('file upload');
        const fileData = await this.http.post(
            "/crm/update_attachment_location",
            {
                csrf_token: odoo.csrf_token,
                model: this.props.record.resModel,
                id: this.props.record.resId,
                lat: this.lat,
                long: this.long,
            },
            "text"
        );
        const { action, record } = this.props;
        if (action) {
            const { model, resId, resModel } = record;
            await this.env.services.orm.call(resModel, action, [resId], {
                attachment_ids: files.map((file) => file.id),
            });
            await record.load();
            model.notify();
        }
    }

    beforeOpen() {
        
        console.log('before open');
        return this.props.record.save();
    }
}

LocationDocumentWidget.template = "web.AttachDocument";
LocationDocumentWidget.components = {
    FileInput,
};
LocationDocumentWidget.props = {
    ...standardWidgetProps,
    string: { type: String },
    action: { type: String, optional: true },
    highlight: { type: Boolean },
};
LocationDocumentWidget.extractProps = ({ attrs }) => {
    const { action, highlight, string } = attrs;
    return {
        action,
        highlight: !!highlight,
        string,
    };
};

registry.category("view_widgets").add("attach_document_location", LocationDocumentWidget);