function formatInvoice(total,mode = "normal"){let label;if(mode==="preview"){label="Total: "+total.toFixed(2)}else{label = "Total: "+total.toFixed(2)}return label}
module.exports={formatInvoice};
